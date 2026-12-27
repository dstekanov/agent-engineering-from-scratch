"""Count dispatches and row sums independently of both capture programs."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

if not __debug__:
    raise SystemExit("Enable assertions")
root = Path(__file__).resolve().parents[1]
base = root.parent / "005-ego-online-evaluation"
expected = json.loads((base / "environment.json").read_text())["binary_sha256_both_builds"]
inputs = json.loads((root / "inputs.json").read_text())
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "raw/first"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(arm, i):
    name = f"{arm}-{i}"
    with gzip.open(folder / (name + ".json.gz")) as stream:
        r = json.load(stream)
    assert r["id"] == name and not r.get("error") and r["binary"] == expected
    assert r["driver"] == sha((root / "scripts/restart.py").read_bytes())
    assert r["profile"] == sha((base / "fixtures/profile.json").read_bytes())
    first, last, again, twice = steps = r["steps"]
    assert [s["key"] for s in steps] == ["first", arm, "restart-1", "restart-2"]
    for step in steps[:2]:
        assert step["sha256"] == sha(json.dumps(inputs[step["key"]], separators=(",", ":"), sort_keys=True).encode())
        assert step["ack"] == {"partialSuccess": {}}
    assert [s["calls"] for s in steps] == [1, 3, 3, 3]
    assert len(r["requests"]) == 3
    items = []
    for j, call in enumerate(r["requests"]):
        assert sha(call["body"].encode()) == call["sha256"]
        assert steps[int(j > 0)]["sent"] < call["received"] <= call["sending"] < steps[int(j > 0)]["at"]
        req = json.loads(call["body"])
        assert req["model"] == "fixture-v1" and list(req["questions"]) == ["grounded"]
        assert call["reply"]["answers"]["grounded"]["noul"] == 0.9
        items.append(req["state"]["tool_calls"][0]["result"]["item"])
    assert items == ([1, 1, 2] if arm == "growth" else [1, 3, 4])
    assert len({s["budget"]["day"] for s in steps} | {r["started"][:10], r["finished"][:10]}) == 1
    for step in steps:
        assert step["budget"]["reserved"] == {"jevCalls": 0, "judgeTokens": 0}
        assert step["budget"]["spent"]["judgeTokens"] == 0
    for field in ("results", "evals"):
        assert last[field] == again[field] == twice[field]
    history, = last["results"].values()
    assert len({m["resultId"] for m in history}) == len(history) == 2
    assert list(first["results"].values()) == [history[:1]]
    assert [m["perInvocationScores"] for m in history] == [[0.9], [0.9, 0.9]]
    assert [m["evalSetItemId"] for m in history] == ["study005-E", "study005-E" if arm == "growth" else "study005-split"]
    assert sorted(x["jev_calls"] for x in last["evals"]) == ([2] if arm == "growth" else [1, 2])
    total = sum(x["jev_calls"] for x in last["evals"])
    spend = [s["budget"]["spent"]["jevCalls"] for s in steps]
    assert spend == [1, 3, total, total]
    return {"spend": spend, "rows": len(last["evals"]), "row_sum": total,
            "results": len(history), "dispatches": len(items), "missing": len(items)-total}


receipt = {}
for arm in ("growth", "split"):
    records = [check(arm, i) for i in range(1, 4)]
    assert records[0] == records[1] == records[2]
    receipt[arm] = {"repeats": len(records), **records[0]}
print(json.dumps(receipt, sort_keys=True, indent=2))
