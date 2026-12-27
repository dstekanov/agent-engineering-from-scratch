"""External, loopback-only EGO probe. Never write to the archive or retain secrets."""

import concurrent.futures as futures
import contextlib
import gzip
import http.client
import http.server
import json
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "005-ego-online-evaluation/scripts"))
from run import LOCAL, digest, encode, now, wait_for  # noqa: E402

REV = "fdbc73d32bfe246192941e6fba7fc374e4cdd0d1"
INPUT = ROOT / "fixtures.json"
FIX = json.loads(INPUT.read_bytes())
ZONES = dict(utc="UTC", east="Pacific/Kiritimati", west="Etc/GMT+12")


def post(port, path, obj=None, key=None, content="application/json"):
    headers = {"Content-Type": content}
    if key:
        headers["Authorization"] = "Bearer " + key
    with contextlib.closing(
        http.client.HTTPConnection(LOCAL, port, timeout=10)
    ) as conn:
        body = obj if obj is None or isinstance(obj, bytes) else encode(obj)
        conn.request("GET" if body is None else "POST", path, body, headers)
        response = conn.getresponse()
        raw = response.read()
        if response.status not in (200, 201):
            if path == "/api/evaluate":
                return {"http": response.status}
            raise RuntimeError(path, response.status)
        return json.loads(raw)


class Provider(http.server.ThreadingHTTPServer):
    """Hold the first selected dispatch until the observer explicitly releases it."""

    daemon_threads = False

    def __init__(self, spec, calls):
        super().__init__((LOCAL, 0), Handler)
        self.spec, self.calls = spec, calls
        self.lock, self.gate = threading.Lock(), threading.Event()
        self.gate.set()
        self.op, self.hold, self.fault = None, 0, "ok"
        self.drop = False

    def arm(self, op, hold=1, fault="ok"):
        self.op, self.hold, self.fault, self.drop = op, hold, fault, False
        self.gate.clear()

    def response(self, body, family):
        if family == "jev":
            fault = self.fault
            if fault == "retry":
                self.fault = "ok"
            if fault in ("400", "retry"):
                return (400 if fault == "400" else 503), {"error": "synthetic refusal"}
            return 200, {
                "answers": {}
                if fault == "empty"
                else {k: {"type": "noul", "noul": 0.9} for k in body["questions"]}
            }
        text = body["contents"][0]["parts"][0]["text"]
        if "Your Sentence Segmentation Output" in text:
            reply = "<sentence>Amber.</sentence>"
        else:
            reply = "sentence: Amber.\nlabel: supported\nrationale: synthetic\nsupporting_excerpt: amber\ncontradicting_excerpt: null"
        data = {
            "candidates": [
                {
                    "content": {"role": "model", "parts": [{"text": reply}]},
                    "finishReason": "STOP",
                }
            ]
        }
        if self.spec.get("usage", 100):
            data["usageMetadata"] = {"totalTokenCount": self.spec.get("usage", 100)}
        return 200, data


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        s = self.server
        family = "jev" if self.path == "/decide" else "judge"
        if "Authorization" in self.headers or (
            family == "judge" and ":generateContent" not in self.path
        ):
            return self.send_error(400)
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        with s.lock:
            status, reply = s.response(json.loads(raw), family)
            rid = len(s.calls) + 1
            markers = sorted(
                set(re.findall(r"([A-Z]) (?:save amber|item [0-9])", raw.decode()))
            )
            entry = dict(
                id=rid,
                op=s.op,
                family=family,
                received=now(),
                sha256=digest(raw),
                labels=markers,
                body=raw.decode(),
            )
            s.calls.append(entry)
            held = rid >= s.hold
        if held and not s.gate.wait(50):
            entry["timeout"] = True
            return self.send_error(504)
        if s.drop:
            entry["withheld"] = now()
            return
        entry.update(sending=now(), http=status, reply=reply)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(encode(reply))


class Archive:
    process = None
    zone = "UTC"
    case = ""

    def __init__(self, binary, folder, record, provider):
        self.binary, self.folder, self.rec, self.provider = (
            binary,
            folder,
            record,
            provider,
        )
        self.spec = provider.spec
        self.auth = {"": secrets.token_hex(24)}
        (folder / "ingest").write_text(self.auth[""])
        (folder / "config").write_bytes(encode(self.spec["config"]))

    def api(self, path, data=None):
        return post(self.http, "/api/" + path, data)["data"]

    def start(self):
        with contextlib.ExitStack() as stack:
            sockets = [stack.enter_context(socket.socket()) for _ in range(4)]
            for sock in sockets:
                sock.bind((LOCAL, 0))
            ports = [s.getsockname()[1] for s in sockets]
        self.http, self.otlp = ports[:2]
        flags = ["addr", "otlp-addr", "otlp-grpc-addr", "health-addr"]
        argv = [
            self.binary,
            "serve",
            "--session-db",
            "sessions.db",
            "--otlp-token-file",
            "ingest",
            "--usage-tenant-attr",
            "tenant.id",
            "--online-config",
            "config",
            "--eval-daily-tokens",
            "200",
        ]
        if self.spec.get("retention"):
            argv += [
                "--session-retention",
                "1s",
                "--sampled-retention",
                "1s",
                "--runs-retention",
                "1s",
            ]
        argv += [f"--{flag}={LOCAL}:{p}" for flag, p in zip(flags, ports)]
        url = "http://127.0.0.1:" + str(self.provider.server_port)
        env = dict(
            HOME=str(self.folder),
            TZ=self.zone,
            EGO_DECISION_URL=url + "/decide",
            EGO_DECISION_MODEL="fixture-v1",
            GOOGLE_GEMINI_BASE_URL=url,
            GEMINI_API_KEY="synthetic",
            HTTPS_PROXY="http://127.0.0.1:1",
        )
        self.process = subprocess.Popen(
            argv,
            cwd=self.folder,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        def ready():
            if self.process.poll() is not None:
                raise RuntimeError("startup", self.process.returncode)
            try:
                return self.api("online/status")["profiles"]
            except ConnectionRefusedError:
                return False

        wait_for(ready, 12)
        self.db = sqlite3.connect(
            (self.folder / "sessions.db").as_uri() + "?mode=ro", uri=True
        )
        self.db.row_factory = sqlite3.Row
        if self.spec.get("senders") and len(self.auth) == 1:
            for who in ("north", "south"):
                self.api("admin/senders", {"id": who, "name": who})
                self.auth[who] = self.api(
                    "admin/senders/" + who + "/tokens", {"label": "br"}
                )["token"]

    def stop(self, hard=False):
        if self.process is None:
            return
        if getattr(self, "db", None):
            self.db.close()
        if hard:
            self.process.kill()
        else:
            self.process.terminate()
        try:
            rc = self.process.wait(8)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
            raise
        self.rec["exits"].append(dict(hard=hard, rc=rc, at=now()))
        self.process = None

    def query(self, sql):
        return [dict(row) for row in self.db.execute(sql)]

    def rows(self):
        return self.query("SELECT * FROM online_evals ORDER BY session_id")

    def snapshot(self, op):
        st = self.api("online/status")
        limits = self.api("usage/limits")
        s = dict(
            op=op,
            at=now(),
            zone=self.zone,
            n=len(self.provider.calls),
            **{k: st[k] for k in ("counts", "budget", "profiles", "queue")},
            interactive=next(x["used"] for x in limits if x["key"] == "eval.tokens"),
            rows=self.rows(),
            sessions=self.query("SELECT session_id FROM sessions ORDER BY session_id"),
            state=self.query(
                "SELECT * FROM online_state WHERE key IN ('findings_spent','labels_recalibrated_ms')"
            ),
            results=self.query(
                "SELECT result_id,run_id,eval_set_item_id,trace_id,evaluator_name,status,score,created_at,per_invocation_scores_json FROM run_results ORDER BY rowid"
            ),
        )
        self.rec["states"].append(s)
        return s

    def send(self, code):
        who = (
            ("south" if code[0] == "B" else "north") if self.spec.get("senders") else ""
        )
        raw = encode(FIX["bodies"][code]).replace(b"@CASE@", self.case.encode())
        event = dict(op=code, at=now(), sha256=digest(raw), sender=who, case=self.case)
        event["ack"] = post(self.otlp, "/v1/traces", raw, self.auth[who])
        event["received"] = now()
        return event

    def purge(self, preview):
        result = self.api("admin/purge-sessions", {"ids": ["br-A"], "dryRun": preview})
        self.rec["purges"].append(dict(at=now(), preview=preview, result=result))

    def upload(self):
        self.provider.op = "upload"
        cfg = self.spec["config"]["profiles"][0]
        raw = (
            b'--br\r\nContent-Disposition: form-data; name="config"\r\n\r\n'
            + encode({"evaluators": cfg["evaluators"]})
            + b'\r\n--br\r\nContent-Disposition: form-data; name="trace_files"; filename="br.json"\r\n'
            b"Content-Type: application/json\r\n\r\n"
            + encode(FIX["bodies"]["U1"])
            + b"\r\n--br--\r\n"
        )
        response = post(
            self.http, "/api/evaluate", raw, None, "multipart/form-data; boundary=br"
        )
        self.rec["uploads"].append(
            dict(at=now(), sha256=digest(raw), http=response.get("http", 200))
        )

    def score(self, op):
        p = self.provider
        before = self.rows()
        counts = self.api("online/status")["counts"]
        start = len(p.calls)
        faults = self.spec.get("faults")
        fault = faults[len(self.rec["ingest"])] if faults else "ok"
        p.arm(op, start + self.spec.get("interrupt", 1), fault)
        self.rec["ingest"].append(self.send(op))

        def decided():
            current = self.api("online/status")["counts"]
            return self.rows() != before or any(
                v > counts.get(k, 0)
                for k, v in current.items()
                if not k.startswith("sampled_")
            )

        wait_for(lambda: len(p.calls) >= p.hold or decided(), 45 if op == "AL" else 15)
        if len(p.calls) >= p.hold:
            self.snapshot("held-" + op)
            if self.spec.get("interrupt"):
                return
            if self.spec.get("midnight") and op == "B1":
                if not now()[11:16] == "23:59":
                    raise RuntimeError("outside midnight window")
                wait_for(lambda: now()[11:16] == "00:00", 45)
                self.snapshot("held-after-midnight")
            if self.spec.get("erase"):
                self.purge(False)
            if self.spec.get("simultaneous") and op == "B1":
                wait_for(lambda: len(p.calls) >= start + 2, 9)
                self.snapshot("two-inflight")
            if self.spec.get("overlap"):
                with futures.ThreadPoolExecutor(3) as pool:
                    self.rec["ingest"].extend(pool.map(self.send, ["B1", "C1", "D1"]))
                wait_for(lambda: self.api("online/status")["queue"] == 3, 10)
                self.snapshot("queued")
            p.gate.set()
            if self.spec.get("overlap"):
                wait_for(
                    lambda: len(self.rows()) == 3
                    and self.api("online/status")["counts"].get("budget")
                )
            elif self.spec.get("erase"):
                wait_for(
                    lambda: self.query(
                        "SELECT value FROM online_state WHERE key='findings_spent'"
                    ),
                    12,
                )
            else:
                wait_for(decided, 15)
                if self.spec.get("simultaneous") and op == "B1":
                    wait_for(self.calibrated, 8)
        self.snapshot(op)

    def calibrated(self):
        return self.query(
            "SELECT value FROM online_state WHERE key='labels_recalibrated_ms'"
        )

    def run(self):
        p = self.provider
        self.start()
        self.snapshot("cold")
        for op in self.spec["actions"]:
            if op[0].isupper():
                if self.spec.get("overlap") and op != "A1":
                    continue
                self.score(op)
                continue
            if op == "kill":
                self.stop(True)
                p.drop = True
                p.gate.set()
                if self.spec.get("interrupt"):
                    wait_for(lambda: "withheld" in p.calls[-1], 5)
                continue
            if op == "restart" or op in ZONES:
                self.stop()
                self.zone = ZONES.get(op, self.zone)
                self.start()
            elif op == "promote":
                self.api("online/golden", {"sessionId": "br-A"})
                self.case = self.query("SELECT case_id FROM golden_cases")[0]["case_id"]
            elif op == "recalibrate":
                p.op = "recalibrate"
                wait_for(self.calibrated, 10)
            elif op in ("preview", "purge"):
                self.purge(op == "preview")
            elif op == "upload":
                self.upload()
            elif op == "sweep":
                p.op = "sweep"
                self.rec["sweep"] = self.api("online/findings/sweep", {})
            elif op == "pruned":
                wait_for(
                    lambda: not self.query(
                        "SELECT session_id FROM sessions WHERE session_id='br-A'"
                    ),
                    16,
                )
            elif op == "expire":
                wait_for(lambda: self.query("SELECT session_id FROM sessions"), 16)
                time.sleep(2)
            elif op != "rollover":
                raise ValueError(op)
            self.snapshot(op)


def capture(binary, out, name, sha):
    spec = FIX["arms"][name]
    start = time.monotonic()
    record = dict(
        revision=REV,
        binary=sha,
        fixture=digest(INPUT.read_bytes()),
        arm=digest(encode(spec)),
        driver=digest(Path(__file__).read_bytes()),
        id=name,
        run=out.name,
        started=now(),
        calls=[],
        states=[],
        exits=[],
        ingest=[],
        uploads=[],
        purges=[],
    )
    try:
        with tempfile.TemporaryDirectory() as tmp, Provider(spec, record["calls"]) as p:
            thread = threading.Thread(target=p.serve_forever, args=(0.05,), daemon=True)
            thread.start()
            a = Archive(binary, Path(tmp), record, p)
            try:
                a.run()
            finally:
                p.gate.set()
                p.shutdown()
                a.stop()
                thread.join()
    except Exception as exc:
        record["error"] = dict(
            type=type(exc).__name__,
            lines=[f.lineno for f in traceback.extract_tb(exc.__traceback__)],
            detail=str(exc)[:120]
            if isinstance(exc, (RuntimeError, TimeoutError, KeyError, sqlite3.Error))
            else "",
        )
    record.update(finished=now(), seconds=round(time.monotonic() - start, 4))
    with gzip.open(out / (name + ".json.gz"), "xb") as f:
        f.write(encode(record) + b"\n")
    print(out.name, name, record.get("error", "complete"), flush=True)
    return "error" not in record


if __name__ == "__main__":
    binary, out = map(lambda x: Path(x).resolve(), sys.argv[1:3])
    sha = digest(binary.read_bytes())
    if sha != "7ade4afe750586d1d39cf9195a88d5236bc20ea35f5f7019b44c77ad8f681381":
        raise ValueError("review different binary before replication")
    names = sys.argv[3:] or [k for k, v in FIX["arms"].items() if not v.get("midnight")]
    out.mkdir()
    with futures.ThreadPoolExecutor(7) as pool:
        jobs = [pool.submit(capture, binary, out, n, sha) for n in names]
    if not all([j.result() for j in jobs]):
        raise SystemExit(1)
