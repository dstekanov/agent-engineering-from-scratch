"""Measure unmodified EGO through loopback and read-only SQLite. Never load the oracle."""
import concurrent.futures
import contextlib
import gzip
import http.client
import http.server
import json
from pathlib import Path
import shlex
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "005-ego-online-evaluation/scripts"))
import run

run.PROFILE = ROOT / "fixtures/profile.json"
SCHEDULES = ROOT / "fixtures/schedules.json.gz"
LIVE = "p006-v1"


@contextlib.contextmanager
def provider(calls):
    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != "/decide" or "Authorization" in self.headers:
                return self.send_error(400)
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            p = json.loads(raw)
            state = run.encode(p["state"])
            low = b"DENIED" in state and b"RESTORED" not in state
            answers = {q: {"type": "noul", "noul": 0.1 if low and q != "tool_use_appropriate" else 0.9}
                       for q in p["questions"]}
            reply = {"answers": answers}
            calls.append({"received": run.now(), "body": raw.decode(), "sha256": run.digest(raw), "reply": reply})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(run.encode(reply))

    with http.server.HTTPServer((run.LOCAL, 0), Handler) as server:
        t = threading.Thread(target=server.serve_forever, args=(0.1,), daemon=True)
        t.start()
        try:
            yield f"http://{run.LOCAL}:{server.server_port}/decide"
        finally:
            server.shutdown()
            t.join()


def review(api, event):
    route = "golden" if event["event"] == "manual" else "labels"
    body = {"sessionId": LIVE, **{k: v for k, v in event.items() if k != "event"}}
    with contextlib.closing(http.client.HTTPConnection(run.LOCAL, api, timeout=5)) as client:
        client.request("POST", "/api/online/" + route, run.encode(body), {"Content-Type": "application/json"})
        reply = client.getresponse()
        return {"request": body, "http": reply.status, "response": json.loads(reply.read())}


def observe(record, actions, service):
    api, receiver, auth, db = service

    def read(path, data=None):
        return run.request(api, "/api/" + path, run.encode(data) if data else None)["data"]

    def query(sql):
        return [dict(row) for row in db.execute(sql)]

    def cases():
        rows = query("SELECT * FROM golden_cases")
        for row in rows:
            row["data"] = json.loads(row["data"])
        return rows

    def evaluated(session):
        return query("SELECT * FROM online_evals WHERE session_id='" + session + "'")

    def skips():
        return read("online/status")["counts"].get("already_seen", 0)

    for action in actions:
        event = action["event"]
        step = {"event": event, "start": run.now(), "first_call": len(record["calls"])}
        record["steps"].append(step)
        if event in ("manual", "label"):
            step.update(review(api, action))
            step["labels"] = read("online/labels?session=" + LIVE)
            step["listing"] = read("online/golden?kind=ledger")
            step["inputs"] = read("online/golden?replay=1&kind=ledger&with_context=true")
            step["sets"] = read("evalsets")
            if step["sets"]:
                step["reference"] = read("evalsets/" + step["sets"][0]["evalSetId"])
        else:
            session = LIVE if event == "live" else "p006-" + event
            raw = run.encode(action["body"])
            if event != "live":
                case, = cases()
                step["case_id"] = case["case_id"]
                raw = raw.replace(b"@CASE@", case["case_id"].encode())
            old, seen = evaluated(session), skips()
            step.update(session=session, sha256=run.digest(raw), sent=run.now())
            step["ack"] = run.request(receiver, "/v1/traces", raw, auth)

            def summary():
                return read("streaming/sessions?id=" + session)[0]

            step["opened"] = summary()
            run.wait_for(lambda: summary()["isComplete"] and (evaluated(session) != old or skips() > seen))
            step["completed"] = summary()
            step["spans"] = read("streaming/session-spans?session_id=" + session)["spans"]
            step["conversion"] = read("streaming/create-eval-set", {"session_id": session, "eval_set_id": "export"})
            step["row"], = evaluated(session)
            path = "runs/" + step["row"]["run_id"]
            step.update(run=read(path), results=read(path + "/results"))
            if event == "live":
                step["explain"] = read("online/sessions/" + LIVE + "/explain")
            else:
                step["series"] = read("online/golden/results?kind=ledger")
                step["replay_scores"] = query("SELECT * FROM golden_scores ORDER BY version, metric")
        step.update(status=read("online/status"), cases=cases(), scores=query("SELECT * FROM online_scores ORDER BY metric"),
                    end_call=len(record["calls"]), end=run.now())


def capture(binary, out, name, actions):
    start = time.monotonic()
    record = {"id": name, "started": run.now(), "steps": [], "calls": []}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        # Reuse the 005 process isolation and port allocation, with one extra EGO setting.
        launcher = folder / "launch"
        launcher.write_text("#!/bin/sh\nexport EGO_DECISION_MAX_STATE_BYTES=768\nexec " +
                            shlex.quote(str(binary)) + ' "$@"\n')
        launcher.chmod(0o700)
        try:
            with provider(record["calls"]) as endpoint, run.serve(launcher, folder, endpoint) as service:
                observe(record, actions, service)
        except Exception as exc:
            record["error"] = type(exc).__name__ + ": " + str(exc).replace(tmp, "<scratch>")
    record.update(seconds=round(time.monotonic() - start, 3), finished=run.now())
    with gzip.open(out / (name + ".json.gz"), "xb") as f:
        f.write(run.encode(record) + b"\n")
    print(out.name, name, len(record["calls"]), record.get("error", "recorded"), flush=True)
    return "error" not in record


if __name__ == "__main__":
    binary, out = [Path(x).resolve() for x in sys.argv[1:3]]
    schedules = json.loads(gzip.decompress(SCHEDULES.read_bytes()))
    names = sys.argv[3:] or list(schedules)
    out.mkdir()
    meta = {k: run.digest(p.read_bytes()) for k, p in {
        "binary": binary, "profile": run.PROFILE, "driver": Path(__file__),
        "schedules": SCHEDULES, "helper": Path(run.__file__)}.items()}
    meta.update(start=run.now(), workers=16, ids=names)
    with concurrent.futures.ThreadPoolExecutor(meta["workers"]) as pool:
        jobs = [pool.submit(capture, binary, out, n, schedules[n]) for n in names]
    meta.update(end=run.now(), recorded=sum(j.result() for j in jobs))
    with (out / "run.json").open("xb") as f:
        f.write(run.encode(meta) + b"\n")
    if meta["recorded"] != len(names):
        raise SystemExit(1)
