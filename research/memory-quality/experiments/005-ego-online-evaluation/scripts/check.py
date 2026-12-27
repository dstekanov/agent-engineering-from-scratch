"""Reconstruct observations without importing the driver. No server, database or network."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if not __debug__:
    raise SystemExit("Run with assertions enabled")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()


def read(path):
    with gzip.open(path) as stream:
        obj = json.loads(stream.read())
    assert "error" not in obj and path.name == obj["id"] + ".json.gz"
    return obj


def exported(o):
    return o["conversion"]["evalSet"]["eval_cases"][0]["conversation"]


def ids(items):
    return [i["invocation_id"] for i in items]


def projection(o):
    # Offline comparison only. These fixtures have unique call IDs per turn,
    # no cuts, no pending turns, no context docs, and a two-turn window.
    states = []
    for inv in exported(o)[-2:]:
        assert not any(inv.get(k) for k in ("context", "pending", "input_cut"))
        data = inv.get("intermediate_data", {})
        tools = []
        for call in data.get("tool_uses", []):
            tool = {"args": call["args"], "name": call["name"]}
            matches = [r["response"] for r in data.get("tool_responses", []) if r["id"] == call["id"]]
            if matches:
                assert all(r == matches[0] for r in matches)
                tool["result"] = matches[0]
            tools.append(tool)
        state = {"user_input": inv["user_content"]["parts"][0]["text"],
                 "final_response": inv["final_response"]["parts"][0]["text"], "tool_calls": tools}
        if states:
            state["earlier_turns"] = [{"user": states[0]["user_input"], "agent": states[0]["final_response"]}]
        states.append(state)
    return states


def spans(body):
    return body["resourceSpans"][0]["scopeSpans"][0]["spans"]


def validate_fixture(body):
    for s in spans(body):
        for k, size in (("spanId", 16), ("parentSpanId", 16), ("traceId", 32)):
            if k in s:
                assert re.fullmatch("[a-f0-9]{%d}" % size, s[k]) and int(s[k], 16)
        assert int(s["startTimeUnixNano"]) < int(s["endTimeUnixNano"])


def fixtures():
    groups = defaultdict(list)
    known = {}
    for line in (ROOT / "fixtures/otlp.jsonl").read_text().splitlines():
        r = json.loads(line)
        assert r["step"] == len(groups[r["arm"]])
        assert sha(canonical(r["body"])) == r["sha256"]
        validate_fixture(r["body"])
        groups[r["arm"]].append(r)
        for s in spans(r["body"]):
            assert known.setdefault(s["spanId"], s) == s
    for batches in groups.values():
        tree = {s["spanId"]: s for b in batches for s in spans(b["body"])}
        for s in tree.values():
            if "parentSpanId" in s:
                p = tree[s["parentSpanId"]]
                assert p["traceId"] == s["traceId"]
                assert int(p["startTimeUnixNano"]) <= int(s["startTimeUnixNano"])
                assert int(p["endTimeUnixNano"]) >= int(s["endTimeUnixNano"])
    assert len(groups) == 13 and sum(map(len, groups.values())) == 27
    assert spans(groups["G-order"][0]["body"]) == spans(groups["G-dup"][0]["body"])[::-1]
    return groups


def calls(r):
    values = []
    for item in r["requests"]:
        assert item["received"] <= item["sending"] and sha(item["body"].encode()) == item["sha256"]
        p = json.loads(item["body"])
        assert p["model"] == "fixture-v1" and list(p["questions"]) == ["grounded"]
        score = item["reply"]["answers"]["grounded"]["noul"]
        assert score == (0.1 if "DENIED" in canonical(p["state"]).decode() else 0.9)
        values.append(score)
    return values


def verify_record(r, group):
    scores = calls(r)
    delivered = []
    for i, ack in enumerate(r["ingest"]):
        assert ack["step"] == i and ack["sha256"] == group[i]["sha256"] and ack["ack"] == {"partialSuccess": {}}
        delivered.extend(spans(group[i]["body"]))
        s = ack["session"]
        assert s["sessionId"] == r["session"] and s["spanCount"] == len(delivered) and not s["isComplete"]
    assert len(r["ingest"]) == (r["prefix"] or len(group))
    for o in r["observations"]:
        submitted = [s for b in group[:o["step"] + 1] for s in spans(b["body"])]
        assert Counter(s["spanId"] for s in submitted) == Counter(s["span_id"] for s in o["spans"])
        assert o["session"]["spanCount"] == len(submitted)
        assert o["session"]["sessionId"] == r["session"]
        assert o["conversion"]["numInvocations"] == len(exported(o))
        if o["session"]["isComplete"]:
            assert ids(exported(o)) == [i["invocationId"] for i in o["session"]["invocations"]]
        if o["event"] == "held":
            assert not o["scores"] and not o["evals"] and o["status"]["budget"]["reserved"]["jevCalls"] == 3
            continue
        assert o["session"]["scored"] and o["status"]["budget"]["spent"]["jevCalls"] == o["calls"]
        assert o["status"]["budget"]["reserved"]["jevCalls"] == 0
        ev, = o["evals"]
        sc, = o["scores"]
        assert ev["session_id"] == sc["session_id"] == r["session"]
        assert ev["at_ms"] == sc["at_ms"] and ev["lane"] == "base" and ev["judge_tokens"] == 0
        assert ev["run_id"] == o["run"]["runId"] == o["explain"]["run_id"]
        result = o["results"][-1]
        assert ev["trace_id"] == result["traceId"] and result["evalSetItemId"] == r["session"]
        assert result["evaluatorName"] == sc["metric"] == "jev_grounded"
        expected = scores[o["calls"] - ev["jev_calls"]:o["calls"]]
        assert expected == result["perInvocationScores"]
        assert sum(expected) / len(expected) == sc["score"] == result["score"] == o["explain"]["metrics"][0]["score"]
        assert sc["judge"] and sc["status"] == ("passed" if sc["score"] >= 0.5 else "failed")
        assert sorted(ids(result["details"]["turns"])) == sorted(ids(o["explain"]["metrics"][0]["decisions"]))
    assert r["observations"][-1]["event"] == "complete" and r["observations"][-1]["session"]["isComplete"]


def verify_run(folder, groups):
    meta = json.loads((folder / "run.json").read_text())
    assert meta["driver"] == sha((ROOT / "scripts/run.py").read_bytes())
    assert meta["profile"] == sha((ROOT / "fixtures/profile.json").read_bytes())
    records = {r["id"]: r for r in map(read, folder.glob("*.json.gz"))}
    assert len(records) == meta["completed"] == meta["jobs"] == 27
    for r in records.values():
        verify_record(r, groups[r["arm"]])
        assert r["observations"][-1]["calls"] == len(r["requests"])
    metrics = Counter()
    table = {}
    for arm, group in groups.items():
        live = records[arm + "-live"]
        obs = live["observations"]
        if arm == "H":
            a, b, written, end = obs
            req, = live["requests"]
            assert req["received"] < a["observed"] < b["observed"] < live["released"] <= req["sending"] < written["time"]
            assert a["session"]["isComplete"] and not b["session"]["isComplete"] and not written["session"]["isComplete"]
            assert exported(b) == exported(written) == exported(end)
            assert written["scores"] == end["scores"] and written["results"] == end["results"]
            obs = [a, end]
        assert len(obs) == len(group)
        paid = obs[0] if arm != "H" else written
        initial = paid["results"][0]
        assert len(paid["results"]) == 1 and paid["evals"][0]["invocations"] == len(exported(obs[0]))
        assert ids(initial["details"]["turns"]) == ids(exported(obs[0])[-2:])
        before = live["requests"][:min(2, len(exported(obs[0])))]
        values = []
        for i, o in enumerate(obs):
            scored = records[f"{arm}-fresh{i+1}"] if i else live
            final = scored["observations"][-1] if i else paid
            selected = final["results"][-1]["details"]["turns"]
            wire = scored["requests"] if i else before
            if i:
                assert exported(o) == exported(final) and o["spans"] == final["spans"]
                assert final["evals"][0]["invocations"] == len(exported(o))
                assert final["status"]["counts"] == {"sampled_base": 1}
            assert ids(selected) == ids(exported(o)[-2:])
            assert projection(o) == [json.loads(q["body"])["state"] for q in wire]
            assert [t["user_input"] for t in selected] == [x["user_input"] for x in projection(o)]
            different = [q["body"] for q in before] != [q["body"] for q in wire]
            assert different == (projection(obs[0]) != projection(o))
            if i:
                metrics["updated_states"] += 1
                metrics["changed_requests"] += different
                metrics["changed_selected_export"] += exported(obs[0])[-2:] != exported(o)[-2:]
                if arm == "E":
                    assert o["status"]["counts"] == {"sampled_base": 2}
                    assert o["evals"][0]["invocations"] == o["evals"][0]["jev_calls"] == 2
                    assert len(live["requests"]) == 3 and [c["body"] for c in live["requests"][1:]] == [c["body"] for c in wire]
                    assert o["results"][0] == initial and len({v["resultId"] for v in o["results"]}) == 2
                    assert o["evals"][0]["at_ms"] > paid["evals"][0]["at_ms"]
                else:
                    assert o["status"]["counts"] == {"already_seen": i, "sampled_base": 1}
                    assert all(o[k] == paid[k] for k in ("evals", "scores", "results", "explain"))
                    assert o["calls"] == len(before)
                    metrics["changed_but_skipped"] += different
                    metrics["unchanged_skipped"] += not different
            values.append({"spans": len(o["spans"]), "invocations": ids(exported(o)),
                           "selected_at_first_completion": ids(selected),
                           "live_calls_cumulative": o["calls"], "live_score": o["scores"][0]["score"] if o["scores"] else None,
                           "fresh_score": final["scores"][0]["score"],
                           "first_completion_request_sha256": [q["sha256"] for q in wire],
                           "projection_sha256": sha(canonical(projection(o))), "changed_from_initial": different})
        table[arm] = values
    assert table["G-order"][0] == table["G-dup"][0]
    assert exported(records["G-order-live"]["observations"][0]) == exported(records["G-dup-live"]["observations"][0])
    for arm in ("B", "H", "G-change"):
        first, last = [records[arm + "-live"]["observations"][i] for i in (0, -1)]
        assert ids(exported(first)) == ids(exported(last))
        assert "result" not in projection(first)[0]["tool_calls"][0]
        assert projection(last)[0]["tool_calls"][0]["result"]["outcome"] == "DENIED - item unchanged"
    for arm in ("C-ok", "C-no"):
        states = [projection(o)[0]["tool_calls"] for o in records[arm + "-live"]["observations"]]
        assert list(map(len, states)) == [1, 2, 3]
        assert [t["name"] for t in states[-1]] == ["save", "verify", "read_back"]
        assert all(("DENIED" in t["result"]["outcome"]) == (arm == "C-no") for t in states[-1][1:])
        assert len({tuple(v["first_completion_request_sha256"]) for v in table[arm]}) == 3
    detail = [records[key]["observations"][-1]["results"][0]["details"]["turns"]
              for key in ("C-ok-live", "C-ok-fresh2", "C-ok-fresh3")]
    assert detail[0] == detail[1] == detail[2]
    initial, final = records["D-live"]["observations"]
    assert all(s["depth"] == 0 and "parent_span_id" in s for s in initial["spans"])
    assert [s["depth"] for s in final["spans"]] == [0, 1, 1]
    assert set(ids(exported(initial))).isdisjoint(ids(exported(final)))
    assert projection(final)[0]["user_input"] == projection(initial)[0]["user_input"]
    assert projection(final)[0]["final_response"] == projection(initial)[1]["final_response"]
    for arm in ("F-in", "F-out"):
        first, last = records[arm + "-live"]["observations"]
        assert [t["tool_calls"][0]["args"]["item"] for t in projection(first)] == [4, 5]
        assert first["evals"][0]["trace_id"] == spans(groups[arm][0]["body"])[0]["traceId"]
        assert exported(first) != exported(last) and projection(first)[0] == projection(last)[0]
    assert [len(v["invocations"]) for v in table["D"]] == [2, 1]
    assert [k for k, v in table.items() if v[-1]["changed_from_initial"]] == [
        "B", "G-change", "H", "C-ok", "C-no", "D", "E", "F-in"]
    assert table["F-in"][0] == table["F-out"][0] and len(table["F-in"][0]["invocations"]) == 5
    for r in records.values():
        metrics["control_calls" if r["prefix"] else "live_calls"] += len(r["requests"])
        metrics["control_samples" if r["prefix"] else "live_samples"] += r["observations"][-1]["status"]["counts"]["sampled_base"]
    return {"per_matrix": dict(metrics), "states": table}


def supplement(folder, groups):
    s = {r["id"]: r for r in map(read, folder.glob("*.json.gz"))}
    assert set(s) == {"late", "fresh", "restart"}
    for r in s.values():
        verify_record(r, groups[r["arm"]])
    assert s["late"]["case"]["conversation"] == s["fresh"]["case"]["conversation"]
    for name, value in [("late", 0.9), ("fresh", 0.1)]:
        r = s[name]
        assert r["case"]["conversation"] == exported(r["observations"][-1])
        assert r["case"]["scores"] == {"jev_grounded": r["observations"][-1]["scores"][0]["score"]}
        assert r["case"]["scores"] == r["case"]["truth"] == {"jev_grounded": value}
        assert calls(r) == [value, 0.1]
        rp = r["replay"]
        validate_fixture(rp["body"])
        assert sha(canonical(rp["body"])) == rp["sha256"]
        assert r["promotion"]["good"] == (name == "late")
        assert rp["run"]["data"]["spec"]["approach"] == "golden"
        assert all(x["case_id"] == r["promotion"]["case_id"] and x["version"] == "v2" for x in rp["scores"])
        assert rp["live"] == r["observations"][-1]["scores"]
        assert {x["metric"]: x["score"] for x in rp["scores"]} == (
            {"jev_grounded": 0.1, "tool_trajectory_avg_score": 1} if name == "late" else {"jev_grounded": 0.1})
        results = r["interactive"]["response"]["data"]["traceResults"][0]["metricResults"]
        assert [m["score"] for m in results] == [1, 1]
    assert s["late"]["requests"][1]["body"] == s["fresh"]["requests"][0]["body"]
    r = s["restart"]
    last, restored = r["observations"][-1], r["restart"]
    before, after = last["status"]["budget"], restored["status"]["data"]["budget"]
    assert before["day"] == after["day"] and before["spent"]["jevCalls"] == len(r["requests"]) == 3
    assert after["spent"]["jevCalls"] == restored["evals"][0]["jev_calls"] == 2
    assert last["results"] == restored["results"]["data"] and len(last["results"]) == 2
    return {"golden_truth_late_fresh": [0.9, 0.1], "replay_grounded": 0.1, "spent_before_after_restart": [3, 2],
            "requests": sum(len(r["requests"]) for r in s.values())}


if __name__ == "__main__":
    data = fixtures()
    folders = [Path(v) for v in sys.argv[1:]] or [ROOT / "raw" / name for name in ("run01", "run02", "run03", "replay")]
    receipts = []
    for folder in folders:
        receipt = verify_run(folder, data)
        receipt["supplement"] = supplement(folder / "supplement", data)
        receipts.append(receipt)
    assert all(item == receipts[0] for item in receipts)
    print(json.dumps(receipts[0], indent=2, sort_keys=True))
