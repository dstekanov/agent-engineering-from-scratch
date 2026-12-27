"""Exploratory post-005 probes. Entirely local. Uses frozen server driver."""
import concurrent.futures
import gzip
import http.client
import json
from pathlib import Path
import sys
import tempfile

import fixtures
import run


def promote(api, session):
    client = http.client.HTTPConnection(run.LOCAL, api, timeout=5)
    try:
        client.request("POST", "/api/online/golden", run.encode({"sessionId": session}),
                       {"Content-Type": "application/json"})
        reply = client.getresponse()
        body = reply.read()
        if reply.status != 201:
            raise ValueError((reply.status, body[:200]))
        return json.loads(body)["data"]
    finally:
        client.close()


def golden(r, service):
    api, receiver, auth, db = service
    r["promotion"] = promote(api, r["session"])
    case = r["promotion"]["case_id"]
    r["case"] = json.loads(db.execute("SELECT data FROM golden_cases WHERE case_id=?", (case,)).fetchone()[0])
    r["listing"] = run.request(api, "/api/online/golden?replay=1&kind=ledger")
    spans = fixtures.turn("replay")[:3]
    spans[0]["attributes"] += fixtures.attrs({"ego.golden_case": case})
    body = fixtures.export("replay", spans)
    for attribute in body["resourceSpans"][0]["resource"]["attributes"]:
        if attribute["key"] == "service.version":
            attribute["value"]["stringValue"] = "v2"
    raw = run.encode(body)
    r["replay"] = {"body": body, "sha256": run.digest(raw), "sent": run.now(),
                   "ack": run.request(receiver, "/v1/traces", raw, auth)}

    def golden_record():
        return db.execute("SELECT * FROM online_evals WHERE session_id=?", ("study005-replay",)).fetchone()

    run.wait_for(golden_record, 15)
    row = dict(golden_record())
    path = "/api/runs/" + row["run_id"]
    r["replay"].update(evaluation=row, run=run.request(api, path), results=run.request(api, path + "/results"),
                       series=run.request(api, "/api/online/golden/results?kind=ledger"),
                       scores=[dict(x) for x in db.execute("SELECT * FROM golden_scores ORDER BY metric")],
                       live=[dict(x) for x in db.execute("SELECT * FROM online_scores")],
                       status=run.request(api, "/api/online/status"))
    config = {"session_ids": ["study005-replay"], "eval_set_session_id": r["session"],
              "config": {"evaluators": [{"name": "response_match_score"},
                                        {"name": "tool_trajectory_avg_score"}]}}
    r["interactive"] = {"request": config, "response": run.request(api, "/api/evaluate", run.encode(config))}


def job(binary, output, name):
    arm = "E" if name == "restart" else "B"
    r = {"id": name, "arm": arm, "prefix": 2 if name == "fresh" else 0, "started": run.now(),
         "ingest": [], "observations": [], "requests": [], "binary": run.digest(binary.read_bytes())}
    with tempfile.TemporaryDirectory() as temp, run.provider(r["requests"], False) as (url, entered, release):
        folder = Path(temp)
        try:
            with run.serve(binary, folder, url) as service:
                run.measure(r, run.load()[arm], service, entered, release)
                if arm == "B":
                    golden(r, service)
            if arm == "E":
                with run.serve(binary, folder, url) as (api, _, _, db):
                    rid = r["observations"][-1]["evals"][0]["run_id"]
                    r["restart"] = {"time": run.now(), "status": run.request(api, "/api/online/status"),
                                    "results": run.request(api, "/api/runs/" + rid + "/results"),
                                    "evals": [dict(x) for x in db.execute("SELECT * FROM online_evals")]}
        except Exception as exc:
            r["error"] = type(exc).__name__ + ": " + str(exc).replace(temp, "<temp>")
    r["finished"] = run.now()
    with gzip.open(output / (name + ".json.gz"), "xb") as out:
        out.write(run.encode(r) + b"\n")
    print(output.name, name, len(r["requests"]), r.get("error", "recorded"), flush=True)
    return "error" not in r


if __name__ == "__main__":
    binary = Path(sys.argv[1]).resolve()
    with concurrent.futures.ThreadPoolExecutor(9) as pool:
        jobs = []
        for folder in map(Path, sys.argv[2:]):
            folder.mkdir()
            for name in ("late", "fresh", "restart"):
                jobs.append(pool.submit(job, binary, folder, name))
    if not all(j.result() for j in jobs):
        raise SystemExit(1)
