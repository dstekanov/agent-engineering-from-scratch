"""Run stock EGO via loopback, with one temporary archive per trajectory."""
import argparse
import concurrent.futures
import contextlib
import datetime
import gzip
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

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "fixtures/profile.json"
LOCAL = "127.0.0.1"


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds")


def load():
    groups = {}
    for line in (ROOT / "fixtures/otlp.jsonl").read_text().splitlines():
        row = json.loads(line)
        rows = groups.setdefault(row["arm"], [])
        if digest(encode(row["body"])) != row["sha256"] or row["step"] != len(rows):
            raise ValueError("Invalid fixture")
        rows.append(row)
    return groups


def request(port, path, body=None, auth=None):
    conn = http.client.HTTPConnection(LOCAL, port, timeout=5)
    headers = {"Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = "Bearer " + auth
    try:
        conn.request("GET" if body is None else "POST", path, body, headers)
        response = conn.getresponse()
        raw = response.read()
        if response.status != 200:
            raise RuntimeError(f"{path} HTTP {response.status}: {raw[:200]!r}")
        return json.loads(raw)
    finally:
        conn.close()


def wait_for(predicate, seconds=45):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if predicate():
            return
        time.sleep(0.12)
    raise TimeoutError("No observable decision before deadline")


@contextlib.contextmanager
def provider(calls, hold):
    entered, release = threading.Event(), threading.Event()
    if not hold:
        release.set()

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            payload = json.loads(body)
            if self.path != "/decide" or "Authorization" in self.headers:
                return self.send_error(400)
            value = 0.1 if "DENIED" in str(payload["state"]) else 0.9
            reply = {"answers": {k: {"type": "noul", "noul": value} for k in payload["questions"]}}
            item = {"received": now(), "body": body.decode(), "sha256": digest(body), "reply": reply}
            calls.append(item)
            entered.set()
            if not release.wait(35):
                return self.send_error(504)
            item["sending"] = now()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(encode(reply))

    with http.server.HTTPServer((LOCAL, 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.1,), daemon=True)
        thread.start()
        try:
            yield f"http://{LOCAL}:{server.server_port}/decide", entered, release
        finally:
            release.set()
            server.shutdown()
            thread.join()


@contextlib.contextmanager
def serve(binary, folder, endpoint):
    db = folder / "sessions.db"
    auth = secrets.token_hex(24)
    credential = folder / "ingest"
    credential.write_text(auth)
    credential.chmod(0o600)
    with contextlib.ExitStack() as stack:
        sockets = [stack.enter_context(socket.socket()) for _ in range(4)]
        for sock in sockets:
            sock.bind((LOCAL, 0))
        ports = [sock.getsockname()[1] for sock in sockets]
    flags = ["addr", "otlp-addr", "otlp-grpc-addr", "health-addr"]
    argv = [binary, "serve", "--session-db", db, "--otlp-token-file", credential,
            "--online-config", PROFILE] + [f"--{flag}={LOCAL}:{p}" for flag, p in zip(flags, ports)]
    env = {"EGO_DECISION_URL": endpoint, "EGO_DECISION_MODEL": "fixture-v1", "HOME": str(folder)}
    with (folder / "private.log").open("wb") as log:
        process = subprocess.Popen(argv, cwd=folder, env=env, stdout=log, stderr=log)
        try:
            def ready():
                if process.poll() is not None:
                    raise RuntimeError(f"startup exit {process.returncode}")
                try:
                    return bool(request(ports[0], "/api/online/status")["data"]["profiles"])
                except ConnectionRefusedError:
                    return False

            wait_for(ready, 12)
            with contextlib.closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
                conn.row_factory = sqlite3.Row
                yield ports[0], ports[1], auth, conn
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(6)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


def measure(record, batches, service, entered, release):
    api, receiver, auth, conn = service
    session = next(a["value"]["stringValue"] for a in batches[0]["body"]["resourceSpans"][0]
                   ["resource"]["attributes"] if a["key"] == "ego.session_name")
    record["session"] = session
    calls = record["requests"]
    replay = record["prefix"] > 0
    active = record["arm"] == "H" and not replay

    def get(path, body=None):
        return request(api, "/api/" + path, encode(body) if body else None)["data"]

    def summary():
        return get("streaming/sessions?id=" + session)[0]

    def rows(table):
        return [dict(x) for x in conn.execute("SELECT * FROM " + table)]

    def status():
        return get("online/status")

    def snapshot(step, event):
        obj = {"step": step, "event": event, "time": now(), "session": summary(),
               "spans": get("streaming/session-spans?session_id=" + session)["spans"],
               "conversion": get("streaming/create-eval-set", {"session_id": session, "eval_set_id": "export"}),
               "status": status(), "evals": rows("online_evals"), "scores": rows("online_scores"),
               "calls": len(calls)}
        if obj["evals"]:
            rid = obj["evals"][0]["run_id"]
            obj.update(explain=get("online/sessions/" + session + "/explain"),
                       run=get("runs/" + rid), results=get("runs/" + rid + "/results"))
        obj["observed"] = now()
        record["observations"].append(obj)

    def submit(step):
        row = batches[step]
        info = {"step": step, "sha256": row["sha256"], "sent": now()}
        record["ingest"].append(info)
        info["ack"] = request(receiver, "/v1/traces", encode(row["body"]), auth)
        info.update(session=summary(), received=now())

    def settle(step, previous):
        def decided():
            if not summary()["isComplete"]:
                return False
            evaluation = rows("online_evals")
            if evaluation and evaluation != previous["evals"]:
                return True
            counts = status()["counts"]
            return any(not key.startswith("sampled_") and n > previous["status"]["counts"].get(key, 0)
                       for key, n in counts.items())

        wait_for(decided)
        snapshot(step, "complete")

    before = {"evals": [], "status": status()}
    record["initial"] = before["status"]
    if replay:
        for i in range(len(batches)):
            submit(i)
        settle(len(batches) - 1, before)
    elif active:
        submit(0)
        if not entered.wait(15):
            raise TimeoutError("First decision did not enter barrier")
        snapshot(0, "held")
        submit(1)
        snapshot(1, "held")
        record["released"] = now()
        release.set()
        wait_for(lambda: bool(rows("online_evals")), 12)
        snapshot(1, "written")
        settle(1, record["observations"][-1])
    else:
        for step in range(len(batches)):
            submit(step)
            settle(step, before)
            before = record["observations"][-1]


def run(binary, output, arm, prefix, batches):
    name = f"{arm}-" + (f"fresh{prefix}" if prefix else "live")
    start = time.monotonic()
    record = {"id": name, "arm": arm, "prefix": prefix, "started": now(),
              "ingest": [], "observations": [], "requests": []}
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        try:
            with provider(record["requests"], arm == "H" and not prefix) as (url, entered, release):
                with serve(binary, folder, url) as service:
                    measure(record, batches, service, entered, release)
        except Exception as exc:
            record["error"] = type(exc).__name__ + ": " + str(exc).replace(temp, "<temp>")
            if (folder / "private.log").exists():
                # Do not export unreviewed server logs.
                print(name, record["error"], (folder / "private.log").read_text()[-500:], flush=True)
        record.update(finished=now(), seconds=round(time.monotonic() - start, 3))
        with gzip.open(output / (name + ".json.gz"), "xb") as f:
            f.write(encode(record) + b"\n")
    print(name, record.get("error", "recorded"), len(record["requests"]), flush=True)
    return "error" not in record


def main():
    p = argparse.ArgumentParser()
    p.add_argument("binary", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--arms", nargs="+")
    p.add_argument("--workers", type=int, default=16)
    args = p.parse_args()
    binary = args.binary.resolve()
    args.output.mkdir()
    groups = load()
    meta = {"binary": digest(binary.read_bytes()), "profile": digest(PROFILE.read_bytes()),
            "driver": digest(Path(__file__).read_bytes()), "started": now(), "workers": args.workers}
    jobs = []
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        for arm in args.arms or groups:
            batches = groups[arm]
            for prefix in [0, *range(2, len(batches) + 1)]:
                jobs.append(pool.submit(run, binary, args.output, arm, prefix, batches[:prefix or None]))
    ok = [job.result() for job in jobs]
    meta.update(finished=now(), jobs=len(jobs), completed=sum(ok))
    (args.output / "run.json").write_bytes(encode(meta) + b"\n")
    if not all(ok):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
