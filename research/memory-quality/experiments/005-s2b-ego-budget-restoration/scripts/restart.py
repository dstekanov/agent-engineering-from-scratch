"""005-S2b. Two passes, three local decisions, two same-day restarts."""
import concurrent.futures
import gzip
import json
from pathlib import Path
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "005-ego-online-evaluation/scripts"))
import fixtures
import run


def batches():
    a, b = [x["body"] for x in run.load()["E"]]
    spans = [s for i in (3, 4) for s in fixtures.turn("E", i)[:3]]
    for span in spans:
        for attr in span["attributes"]:
            if attr["key"] == "gen_ai.input.messages":
                attr["value"]["stringValue"] = attr["value"]["stringValue"].replace("Save amber", "Please save amber")
    return {"first": a, "growth": b, "split": fixtures.export("split", spans)}


def snapshot(service, calls):
    api, _, _, db = service
    rows = [dict(x) for x in db.execute("SELECT * FROM online_evals ORDER BY session_id")]
    history = {row["run_id"]: run.request(api, "/api/runs/" + row["run_id"] + "/results")["data"]
               for row in rows}
    return {"at": run.now(), "budget": run.request(api, "/api/online/status")["data"]["budget"],
            "evals": rows, "results": history, "calls": len(calls)}


def capture(binary, dest, arm, repeat, frozen):
    start = time.monotonic()
    name = f"{arm}-{repeat}"
    r = {"id": name, "started": run.now(), "requests": [], "steps": [], "binary": run.digest(binary.read_bytes()),
         "driver": run.digest(Path(__file__).read_bytes()), "profile": run.digest(run.PROFILE.read_bytes())}
    with tempfile.TemporaryDirectory() as tmp:
        try:
            with run.provider(r["requests"], False) as (url, _, _):
                with run.serve(binary, Path(tmp), url) as service:
                    api, recv, auth, db = service
                    for key in ("first", arm):
                        data = run.encode(frozen[key])
                        before = db.execute("SELECT MAX(at_ms) FROM online_evals").fetchone()[0] or 0
                        step = {"key": key, "sha256": run.digest(data), "sent": run.now()}
                        r["steps"].append(step)
                        step["ack"] = run.request(recv, "/v1/traces", data, auth)
                        run.wait_for(lambda: db.execute("SELECT 1 FROM online_evals WHERE at_ms>?", (before,)).fetchone())
                        step.update(snapshot(service, r["requests"]))
                for n in range(2):
                    with run.serve(binary, Path(tmp), url) as service:
                        r["steps"].append({"key": f"restart-{n+1}", **snapshot(service, r["requests"])})
        except Exception as exc:
            r["error"] = type(exc).__name__ + ": " + str(exc).replace(tmp, "<scratch>")
    r.update(seconds=round(time.monotonic()-start, 3), finished=run.now())
    with gzip.open(dest / (name + ".json.gz"), "xb") as f:
        f.write(run.encode(r) + b"\n")
    print(name, r.get("error", "recorded"), flush=True)
    return "error" not in r


if __name__ == "__main__":
    if sys.argv[1] == "generate":
        print(json.dumps(batches(), sort_keys=True, indent=2))
    else:
        binary, out = [Path(a).resolve() for a in sys.argv[1:]]
        frozen = json.loads((ROOT / "inputs.json").read_text())
        out.mkdir()
        with concurrent.futures.ThreadPoolExecutor(6) as pool:
            jobs = [pool.submit(capture, binary, out, arm, i, frozen)
                    for i in range(1, 4) for arm in ("growth", "split")]
        if not all([j.result() for j in jobs]):
            raise SystemExit(1)
