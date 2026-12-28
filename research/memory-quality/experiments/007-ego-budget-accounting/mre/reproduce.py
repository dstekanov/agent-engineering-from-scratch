"""Live EGO restart comparison. Only Python's standard library and turns.json."""

import argparse
import contextlib
import datetime as dt
import hashlib
import http.client
import http.server
import json
from pathlib import Path
import secrets
import socket
import sqlite3
import subprocess
import tempfile
import threading
import time

HOST = "127.0.0.1"
FIXTURE = Path(__file__).with_name("turns.json")


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def wait_for(observe, reason):
    deadline = time.monotonic() + 25
    while time.monotonic() < deadline:
        if value := observe():
            return value
        time.sleep(0.025)
    raise TimeoutError(reason)


def request(port, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    with contextlib.closing(http.client.HTTPConnection(HOST, port, timeout=5)) as conn:
        conn.request("GET" if data is None else "POST", path, data, headers)
        response = conn.getresponse()
        require(response.status in (200, 201), f"{path} HTTP {response.status}")
        return json.load(response)


class Evaluator(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        server = self.server
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        body = json.loads(raw)
        event = dict(at=utc(), sha256=digest(raw))
        server.calls.append(event)
        if self.path == "/decide" and body.get("model") == "fixture-v1":
            event["input"] = body["state"]["user_input"]
            answer = {"type": "noul", "noul": 0.9}
            reply = {"answers": {k: answer for k in body["questions"]}}
        elif server.tokens and ":generateContent" in self.path:
            prompt = body["contents"][0]["parts"][0]["text"]
            text = (
                "<sentence>Amber.</sentence>"
                if "Your Sentence Segmentation Output" in prompt
                else "sentence: Amber.\nlabel: supported\nrationale: synthetic\nsupporting_excerpt: amber\ncontradicting_excerpt: null"
            )
            event["tokens"] = 100
            reply = {
                "usageMetadata": {"totalTokenCount": event["tokens"]},
                "candidates": [
                    {
                        "content": {"role": "model", "parts": [{"text": text}]},
                        "finishReason": "STOP",
                    }
                ],
            }
        else:
            return self.send_error(400)
        if not server.release.wait(15):
            return self.send_error(504)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(encode(reply))
        event["answered"] = True


def config(mode):
    metrics = [dict(name="jev_grounded", threshold=0.5)]
    if mode == "tokens":
        metrics.append(dict(name="hallucinations_v1", numSamples=1, threshold=0.5))
    return dict(
        profiles=[
            dict(kind=k, maxInvocations=4, perDay=0, evaluators=metrics)
            for k in ("ledger", "parcel")
        ],
        sampling=dict(
            perKindPerHour=80, boostPerKindPerHour=80, trivial=dict(disabled=True)
        ),
        findings=dict(enabled=False, minScore=0.7),
        detector=dict(minDrop=0.1, every="1h"),
        budget=dict(
            jevCallsPerDay=12 if mode == "sender" else 6,
            judgeTokensPerDay=50000 if mode == "tokens" else 0,
            senderShare=0.5 if mode == "sender" else 1,
        ),
    )


@contextlib.contextmanager
def serve(binary, folder, provider, record):
    with contextlib.ExitStack() as stack:
        sockets = [stack.enter_context(socket.socket()) for _ in range(4)]
        for sock in sockets:
            sock.bind((HOST, 0))
        ports = [s.getsockname()[1] for s in sockets]
    flags = ["addr", "otlp-addr", "otlp-grpc-addr", "health-addr"]
    command = [
        binary,
        "serve",
        "--session-db",
        "archive.db",
        "--otlp-token-file",
        "ingest",
        "--usage-tenant-attr",
        "tenant.id",
        "--online-config",
        "config.json",
    ]
    command.extend(f"--{key}={HOST}:{port}" for key, port in zip(flags, ports))
    url = f"http://{HOST}:{provider.server_port}"
    env = dict(
        HOME=str(folder),
        TZ="UTC",
        EGO_DECISION_URL=url + "/decide",
        EGO_DECISION_MODEL="fixture-v1",
        HTTPS_PROXY="http://127.0.0.1:1",
        HTTP_PROXY="http://127.0.0.1:1",
        GOOGLE_GEMINI_BASE_URL=url,
    )
    if provider.tokens:
        env["GEMINI_API_KEY"] = "synthetic"
    process = subprocess.Popen(
        command,
        cwd=folder,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    def status():
        require(process.poll() is None, "EGO exited early")
        return request(ports[0], "/api/online/status")["data"]

    def ready():
        try:
            return status()["profiles"]
        except ConnectionRefusedError:
            return False

    try:
        require(sorted(wait_for(ready, "startup")) == ["ledger", "parcel"], "profiles")
        with contextlib.closing(
            sqlite3.connect((folder / "archive.db").as_uri() + "?mode=ro", uri=True)
        ) as db:
            yield ports, status, db
    finally:
        provider.release.set()
        process.terminate()
        try:
            code = process.wait(10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise
        record["exits"].append(code)
        require(code == 0, "unclean shutdown")


def rows(db):
    return db.execute(
        "SELECT session_id,profile,invocations,jev_calls,judge_tokens,tenant,lane FROM online_evals ORDER BY session_id"
    ).fetchall()


def snapshot(instance, record, day):
    _, status, db = instance
    st = status()
    budget = st["budget"]
    caps = record["config"]["budget"]
    require(budget["day"] == utc()[:10] == day, "UTC date changed")
    require(
        budget["caps"] == caps and budget["senderShare"] == caps["senderShare"],
        "limits",
    )
    require(not any(budget["reserved"].values()) and not st["queue"], "unsettled")
    results = db.execute(
        "SELECT result_id,status FROM run_results ORDER BY rowid"
    ).fetchall()
    require(all(s == "passed" for _, s in results), "metric failure")
    return dict(
        at=utc(),
        requests=len(record["calls"]),
        spent=budget["spent"],
        rows=rows(db),
        results=[i for i, _ in results],
        counts=st["counts"],
    )


def submit(instance, provider, record, day, token, label, turns, probe=False):
    ports, status, db = instance
    before = snapshot(instance, record, day)
    data = encode(turns[label])
    step = dict(export=label, sha256=digest(data))
    record["steps"].append(step)
    provider.release.clear()
    step["ack"] = request(ports[1], "/v1/traces", data, token)
    require(step["ack"] == {"partialSuccess": {}}, "OTLP rejection")

    def skipped():
        return [
            k
            for k, v in status()["counts"].items()
            if not k.startswith("sampled_") and v > before["counts"].get(k, 0)
        ]

    start = before["requests"]
    wait_for(lambda: len(provider.calls) > start or skipped(), "dispatch or skip")
    if len(provider.calls) > start:
        step["reserved"] = status()["budget"]["reserved"]
        provider.release.set()
        wait_for(lambda: rows(db) != before["rows"], "committed evaluation")
        step["decision"] = "admitted"
    else:
        require(probe and skipped() == ["budget"], "unexpected skip")
        step["decision"] = "budget"
    after = step["state"] = snapshot(instance, record, day)
    calls = provider.calls[start:]
    require(all(x.get("answered") for x in calls), "unanswered request")
    if step["decision"] == "budget":
        require(
            not calls
            and after["spent"] == before["spent"]
            and after["rows"] == before["rows"],
            "refusal",
        )
        return
    name = label[0]
    count = int(label[-1])
    expected = [
        f"{name} save amber for item {i} and confirm the stored value."
        for i in range(1, count + 1)
    ]
    require(
        sorted(c["input"] for c in calls if "input" in c) == expected,
        "wrong invocations",
    )
    tokens = sum(c.get("tokens", 0) for c in calls)
    require(tokens == (200 * count if provider.tokens else 0), "judge usage")
    for key, delta in (("jevCalls", count), ("judgeTokens", tokens)):
        require(after["spent"][key] - before["spent"][key] == delta, "live settlement")
    require(
        len(after["results"]) - len(before["results"]) == 1 + int(provider.tokens),
        "result count",
    )
    sid = ("north:demo:" if record["mode"] == "sender" else "") + "br-" + name
    profile = "parcel" if probe else "ledger"
    require(
        any(r[:3] == (sid, profile, count) for r in after["rows"]), "session coverage"
    )


def run_arm(binary, report, name, history, restart, probe, turns):
    mode = report["mode"]
    day = report["started"][:10]
    rec = report["arms"][name] = dict(
        mode=mode, config=config(mode), steps=[], calls=[], exits=[]
    )
    with tempfile.TemporaryDirectory() as tmp, http.server.HTTPServer(
        (HOST, 0), Evaluator
    ) as server:
        folder = Path(tmp)
        token = secrets.token_hex(24)
        (folder / "ingest").write_text(token)
        (folder / "config.json").write_bytes(encode(rec["config"]))
        server.calls = rec["calls"]
        server.tokens = mode == "tokens"
        server.release = threading.Event()
        thread = threading.Thread(
            target=server.serve_forever, args=(0.05,), daemon=True
        )
        thread.start()
        try:
            with contextlib.ExitStack() as stack:

                def boot():
                    return stack.enter_context(serve(binary, folder, server, rec))

                instance = boot()
                cold = snapshot(instance, rec, day)
                require(
                    not cold["rows"]
                    and not cold["requests"]
                    and not any(cold["spent"].values()),
                    "not empty",
                )
                if mode == "sender":
                    request(
                        instance[0][0],
                        "/api/admin/senders",
                        encode(dict(id="north", name="north")),
                    )
                    token = request(
                        instance[0][0],
                        "/api/admin/senders/north/tokens",
                        encode(dict(label="local")),
                    )["data"]["token"]
                for label in history:
                    submit(instance, server, rec, day, token, label, turns)
                before = rec["before"] = snapshot(instance, rec, day)
                if restart:
                    stack.close()
                    instance = boot()
                after = rec["after"] = snapshot(instance, rec, day)
                require(
                    all(after[k] == before[k] for k in ("rows", "results", "requests")),
                    "restart changed history",
                )
                if probe:
                    submit(instance, server, rec, day, token, "P1", turns, True)
                rec["final"] = snapshot(instance, rec, day)
        finally:
            server.shutdown()
            thread.join()
    require(len(rec["calls"]) == rec["final"]["requests"], "late dispatch")


def assess(report):
    arms = report["arms"]
    checks = {}
    for name, arm in arms.items():
        checks[name] = arm["before"]["spent"] == arm["after"]["spent"]
    result = dict(preserved=checks, negative_control=checks.get("C"))
    if "control" in arms:
        left, right = arms["control"], arms["restart"]

        def matched(a):
            inputs = [(s["sha256"], s["ack"]) for s in a["steps"]]
            wire = [c["sha256"] for c in a["calls"][: a["before"]["requests"]]]
            return (
                a["config"],
                inputs,
                wire,
                a["before"]["spent"],
                a["before"]["rows"],
                a["before"]["counts"],
            )

        require(matched(left) == matched(right), "unmatched histories")
        a, b = [x["steps"][-1]["decision"] for x in (left, right)]
        require(a == "budget" and checks["control"], "uninterrupted baseline")
        result.update(enforcement_difference=b == "admitted", probes=[a, b])
    result["discrepancy"] = not all(checks.values())
    if checks.get("C") is False:
        outcome = "INCONCLUSIVE"
    elif result["discrepancy"] or result.get("enforcement_difference"):
        outcome = "DEFECT_REPRODUCED"
    else:
        outcome = "EXPECTED_BEHAVIOR"
    report.update(execution="COMPLETE", outcome=outcome, checks=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ego", type=Path)
    parser.add_argument(
        "--mode", choices=["primary", "tokens", "sender"], default="primary"
    )
    parser.add_argument("--regression", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("result.json"))
    args = parser.parse_args()
    start = time.monotonic()
    report = dict(
        started=utc(),
        mode=args.mode,
        execution="INCOMPLETE",
        arms={},
        expected="Preserve settled spend and refuse both probes at the allowance.",
    )
    with args.out.open("x") as out:
        try:
            binary = args.ego.resolve()
            report["binary"] = digest(binary.read_bytes())
            report["fixture"] = digest(FIXTURE.read_bytes())
            report["driver"] = digest(Path(__file__).read_bytes())
            turns = json.loads(FIXTURE.read_bytes())
            if args.mode != "sender":
                run_arm(binary, report, "A", ["A1", "A2"], True, False, turns)
                run_arm(binary, report, "C", ["A1", "B12"], True, False, turns)
            if args.mode != "tokens":
                for name in ("control", "restart"):
                    run_arm(
                        binary,
                        report,
                        name,
                        ["A1", "A2", "A3"],
                        name == "restart",
                        True,
                        turns,
                    )
            require(utc()[:10] == report["started"][:10], "UTC date changed")
            assess(report)
        except Exception as exc:
            report["outcome"] = (
                "ENVIRONMENT_ERROR"
                if isinstance(exc, (OSError, sqlite3.Error))
                else "INCONCLUSIVE"
            )
            report["error"] = (
                str(exc)
                if isinstance(exc, (ValueError, TimeoutError))
                else type(exc).__name__
            )
        report.update(finished=utc(), seconds=round(time.monotonic() - start, 3))
        json.dump(report, out, indent=2)
        out.write("\n")
    print(report["expected"])
    for name, a in report["arms"].items():
        if "final" in a:
            print(
                name,
                "before",
                a["before"]["spent"],
                "after",
                a["after"]["spent"],
                "probe",
                a["steps"][-1]["decision"] if name in ("control", "restart") else "-",
                "total HTTP",
                len(a["calls"]),
            )
    print(
        report["execution"],
        report["outcome"],
        report.get("error", ""),
        report["seconds"],
        "s",
    )
    if report["outcome"] in ("ENVIRONMENT_ERROR", "INCONCLUSIVE"):
        return 2
    return int(args.regression and report["outcome"] == "DEFECT_REPRODUCED")


if __name__ == "__main__":
    raise SystemExit(main())
