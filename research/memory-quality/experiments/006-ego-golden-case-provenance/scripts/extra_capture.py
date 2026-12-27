"""006 supplementary driver. Reuse the primary observation path with isolated settings."""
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
from urllib.parse import urlsplit

from capture import ROOT, LIVE, observe, provider, review, run

DATA = ROOT / "fixtures/extension.json.gz"
DEFAULT = run.PROFILE


@contextlib.contextmanager
def gate(endpoint, timing):
    """Relay the unmodified body and delay only the first HTTP response."""
    entered, release = threading.Event(), threading.Event()

    class Relay(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            data = self.rfile.read(int(self.headers["Content-Length"]))
            if self.path != "/decide" or "Authorization" in self.headers:
                return self.send_error(400)
            with contextlib.closing(http.client.HTTPConnection(run.LOCAL, urlsplit(endpoint).port, timeout=5)) as c:
                c.request("POST", self.path, data, {"Content-Type": "application/json"})
                response = c.getresponse()
                raw = response.read()
            if not entered.is_set():
                timing.update(received=run.now(), digest=run.digest(data))
                entered.set()
                if not release.wait(12):
                    return self.send_error(504)
                timing["reply"] = run.now()
            self.send_response(response.status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(raw)

    with http.server.HTTPServer((run.LOCAL, 0), Relay) as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.1,), daemon=True)
        thread.start()
        try:
            yield f"http://{run.LOCAL}:{server.server_port}/decide", entered, release
        finally:
            release.set()
            server.shutdown()
            thread.join()


def intervene(ports, entered, release, timing, late):
    api, receiver, auth = ports

    def snapshot():
        info = run.request(api, "/api/streaming/sessions?id=" + LIVE)["data"][0]
        body = run.encode({"session_id": LIVE, "eval_set_id": "export"})
        conv = run.request(api, "/api/streaming/create-eval-set", body)["data"]
        return {"summary": info, "conversion": conv, "status": run.request(api, "/api/online/status")["data"],
                "at": run.now()}

    if not entered.wait(15):
        raise TimeoutError("No first request at relay")
    timing["before"] = snapshot()
    timing["attempt"] = review(api, {"event": "manual"})
    if late:
        raw = run.encode(late)
        timing.update(sent=run.now(), sha256=run.digest(raw), ack=run.request(receiver, "/v1/traces", raw, auth))
    timing["held"] = snapshot()
    timing["release"] = run.now()
    release.set()
    if late:
        run.wait_for(lambda: run.request(api, "/api/streaming/sessions?id=" + LIVE)["data"][0].get("scored"), 10)
        timing["written"] = snapshot()
        timing["early"] = review(api, {"event": "manual"})
        timing["after"] = snapshot()


def job(binary, out, name, actions):
    start = time.monotonic()
    r = {"id": name, "started": run.now(), "calls": [], "steps": [],
         "profile": run.digest(run.PROFILE.read_bytes()), "max_state": 0 if name in ("P47", "P48") else 768}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        launcher = path / "launch"
        launcher.write_text("#!/bin/sh\nexport EGO_DECISION_MAX_STATE_BYTES=" + str(r["max_state"]) +
                            "\nexec " + shlex.quote(str(binary)) + ' "$@"\n')
        launcher.chmod(0o700)
        try:
            with provider(r["calls"]) as endpoint:
                if name in ("P33", "P34"):
                    r["timing"] = {}
                    with gate(endpoint, r["timing"]) as (url, entered, release), run.serve(launcher, path, url) as service:
                        with concurrent.futures.ThreadPoolExecutor(1) as pool:
                            task = pool.submit(intervene, service[:3], entered, release, r["timing"],
                                               actions[0].get("during_hold"))
                            observe(r, actions, service)
                            task.result()
                else:
                    with run.serve(launcher, path, endpoint) as service:
                        observe(r, actions, service)
        except Exception as exc:
            r["error"] = type(exc).__name__ + ": " + str(exc).replace(tmp, "<scratch>")
    r.update(seconds=round(time.monotonic()-start, 3), finished=run.now())
    with gzip.open(out / (name + ".json.gz"), "xb") as f:
        f.write(run.encode(r) + b"\n")
    print(out.name, name, len(r["calls"]), r.get("error", "recorded"), flush=True)
    return "error" not in r


if __name__ == "__main__":
    binary, dest = [Path(x).resolve() for x in sys.argv[1:3]]
    data = json.loads(gzip.decompress(DATA.read_bytes()))
    names = sys.argv[3:] or list(data)
    dest.mkdir()
    meta = {k: run.digest(p.read_bytes()) for k, p in {
        "binary": binary, "driver": Path(__file__), "schedules": DATA, "helper": Path(run.__file__),
        "capture": ROOT / "scripts/capture.py"}.items()}
    meta.update(start=run.now(), workers=16, ids=names)
    complete = 0
    for profile, group in [("profile", set(names) - {"P45", "P46", "P49", "P50"}),
                           ("wide", {"P45", "P46"}), ("unmasked", {"P49", "P50"})]:
        run.PROFILE = DEFAULT.with_name(profile + ".json")
        with concurrent.futures.ThreadPoolExecutor(meta["workers"]) as pool:
            jobs = [pool.submit(job, binary, dest, n, data[n]) for n in names if n in group]
        complete += sum(j.result() for j in jobs)
    meta.update(end=run.now(), recorded=complete)
    with (dest / "run.json").open("xb") as f:
        f.write(run.encode(meta) + b"\n")
    if complete != len(names):
        raise SystemExit(1)
