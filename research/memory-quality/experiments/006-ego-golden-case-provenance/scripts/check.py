"""Independent offline audit. No imports from the capture or fixture code."""
from collections import Counter
import gzip
import hashlib
import json
import math
from pathlib import Path
import sys

if not __debug__:
    raise SystemExit("Run with assertions enabled")
ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "fixtures"
RAW = ROOT / "raw"
PREV = ROOT.parent / "005-ego-online-evaluation"
BINARY = json.loads((PREV / "environment.json").read_text())["binary_sha256_both_builds"]
QUESTIONS = ["grounded", "task_resolved", "tool_use_appropriate"]
G, T, U = METRICS = ["jev_" + k for k in QUESTIONS]
TRAJ = "tool_trajectory_avg_score"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pack(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def load(p):
    return json.loads(gzip.decompress(p.read_bytes()))


def conv(s):
    return s["conversion"]["evalSet"]["eval_cases"][0]["conversation"]


def mean(seq):
    return sum(seq) / len(seq)


def text(inv, field):
    return inv[field]["parts"][0]["text"]


def tools(inv):
    data = inv["intermediate_data"]
    out = []
    for tc in data["tool_uses"]:
        tool = {"name": tc["name"], "args": tc["args"]}
        results = [t["response"] for t in data.get("tool_responses", []) if t["id"] == tc["id"]]
        if results:
            assert all(x == results[0] for x in results)
            tool["result"] = results[0]
        out.append(tool)
    return out


def validate_calls(name, group, turns, results, cap):
    """Reconstruct expected coverage and averages directly from answered questions."""
    selected = [i for i in turns[-cap:] if not i.get("pending")]
    payloads = []
    for call in group:
        assert sha(call["body"].encode()) == call["sha256"]
        p = json.loads(call["body"])
        assert p["model"] == "fixture-v1"
        answers = call["reply"]["answers"]
        assert set(answers) == set(p["questions"]) <= set(QUESTIONS)
        state = p["state"]
        if name not in ("P47", "P48"):
            assert len(json.dumps(state, ensure_ascii=False, separators=(",", ":")).encode()) <= 768
        for key, value in answers.items():
            observed = [x.get("result", {}).get("outcome") for x in state["tool_calls"]]
            denied = any((o or "").startswith("DENIED") or (o or "").endswith("DENIED") for o in observed)
            low = key != QUESTIONS[2] and denied and "RESTORED amber" not in observed
            assert value == {"type": "noul", "noul": 0.1 if low else 0.9}
        payloads.append((state, answers))
    coverage, scores = {}, {}
    for metric, key in zip(METRICS, QUESTIONS):
        rated = [t for t in selected if key != "grounded" or not (t.get("input_cut") or name == "P24")]
        wire = [(state, a[key]["noul"]) for state, a in payloads if key in a]
        result = results[metric]
        assert len(rated) == len(wire)
        coverage[metric] = [t["invocation_id"] for t in rated]
        if not wire:
            assert result["status"] == "skipped" and result.get("score") is None
            continue
        details = result["details"]["turns"]
        assert [d["invocation_id"] for d in details] == coverage[metric]
        values, history = [], []
        for turn, (state, score), d in zip(rated, wire, details):
            user, answer = text(turn, "user_content"), text(turn, "final_response")
            assert user == state["user_input"] == d["user_input"]
            assert answer == state["final_response"] == d["final_response"]
            assert state.get("earlier_turns", []) == history
            history.append({"user": user, "agent": answer})
            expected = tools(turn)
            sent = state["tool_calls"]
            if name in ("P20", "P21"):
                outcome = sent[0]["result"]["outcome"]
                assert outcome.endswith(" […cut]") and expected[0]["result"]["outcome"].startswith(outcome[:-7])
                expected[0]["result"] = {"item": 1, "outcome": outcome}
            if name in ("P22", "P23"):
                assert expected[0]["result"]["outcome"].endswith("@example.invalid")
                expected[0]["result"] = {"item": 1, "outcome": "[REDACTED]"}
            if name == "P24":
                assert len(turn["context"][0]["content"]) == 1800
                assert state["context_documents"][0]["content"].endswith(" […cut]")
            assert sent == expected and score == d["score"] == d["answer"]["noul"]
            values.append(score)
        assert result["perInvocationScores"] == values and math.isclose(result["score"], mean(values))
        assert result["status"] == ("passed" if mean(values) >= 0.5 else "failed")
        scores[metric] = result["score"]
    return coverage, scores


def check_replay(s, scores, base, against, case):
    version = s["event"]
    assert s["case_id"] == case["case_id"] and s["row"]["reasons"] == "golden:" + s["case_id"]
    assert all(x["case_id"] == s["case_id"] for x in s["replay_scores"])
    rows = [x for x in s["replay_scores"] if x["version"] == version]
    assert all(x["session_id"] == s["session"] for x in rows)
    assert {x["metric"]: x["score"] for x in rows} == scores
    series = s["series"]
    assert series["cases"] == 1 and series["good"] == case["good"]
    latest = series["versions"][-1]
    assert latest["version"] == version and latest["per_metric"] == scores
    assert math.isclose(latest["mean"], mean(scores.values()))
    c = series["comparison"]
    shared = sorted(set(scores) & set(base))
    before, after = [mean([x[k] for k in shared]) for x in (base, scores)]
    assert c["against"] == against and c["shared"] == len(shared) and c["version"] == version
    assert math.isclose(c["before"], before) and math.isclose(c["after"], after)
    down = {k for k in shared if base[k]-scores[k] >= 0.1}
    assert {x["metric"] for x in c.get("regressed", [])} == down
    verdict = "no_baseline" if len(shared) < 3 else (
        "regressed" if before-after >= 0.05 else "improved" if after-before >= 0.05 else "ok")
    assert verdict == c["verdict"]
    return {"against": against, "shared": shared, "before": round(before, 6), "after": round(after, 6),
            "verdict": verdict, "scores": scores}


def check_review(s, action, live, old, n):
    expected = {"sessionId": "p006-v1", **{k: v for k, v in action.items() if k != "event"}}
    assert s["request"] == expected
    refused = not live or (n == "P19" and s["event"] == "label")
    assert s["http"] == (404 if refused else 201)
    assert len(s["cases"]) == len(s["listing"] or []) == len(s["inputs"] or []) <= 1
    if refused:
        assert not s["cases"] and not s["response"]["data"]
        return None
    reply = s["response"]["data"]
    if s["event"] == "label":
        assert reply["label_id"] in [x["label_id"] for x in s["labels"]]
        assert reply["metric"] == action["metric"] and reply["verdict"] == action["verdict"]
        assert reply.get("score") == action.get("score")
        assert reply["judge_score"] == live["values"][reply["metric"]]
    if not s["cases"]:
        assert n == "P12" and action["verdict"] == "disagree" and not s["sets"]
        return None
    case, = s["cases"]
    brief, = s["listing"]
    inputs, = s["inputs"]
    data = case["data"]
    assert brief["case_id"] == case["case_id"] == inputs["case_id"]
    assert all(brief[k] == v for k, v in data.items() if k != "conversation")
    assert "conversation" not in brief
    if old:
        assert all(case[k] == old[k] for k in ("case_id", "created_ms")) and case["updated_ms"] >= old["updated_ms"]
    prior = old["data"] if old and n != "P14" else None
    assert data["conversation"] == (prior["conversation"] if prior else live["current"][-20:])
    assert data["scores"] == (prior["scores"] if prior else live["values"])
    assert (data["version"], data["model"], data["profile"]) == ("v1", "synthetic-model", "ledger")
    if action["event"] == "manual":
        assert data["source"] == "manual" and reply["case_id"] == case["case_id"]
        truth = {**data["scores"], **(prior["truth"] if prior else {})}
    else:
        assert data["source"] == "label"
        truth = {reply["metric"]: reply.get("score", reply["judge_score"])}
    assert truth == data["truth"]
    good = min({**data["scores"], **truth}.values()) >= 0.7
    assert good == bool(case["good"]) == inputs["good"] == brief["good"] == bool(s["sets"])
    assert inputs["turns"] == [{"user": text(t, "user_content")} for t in data["conversation"]]
    assert inputs.get("reference_tools", []) == ([x["name"] for t in data["conversation"] for x in tools(t)] if good else [])
    if good:
        assert s["reference"]["eval_cases"] == [{"eval_id": case["case_id"], "conversation": data["conversation"]}]
    return case


def timing(r, action):
    t = r["timing"]
    assert r["calls"][0]["sha256"] == t["digest"]
    assert t["received"] < t["before"]["at"] < t["held"]["at"] <= t["release"] <= t["reply"]
    assert t["before"]["summary"]["isComplete"] and t["attempt"]["http"] == 404
    for snapshot in (t["before"], t["held"]):
        assert not snapshot["summary"].get("scored")
        assert snapshot["status"]["budget"]["reserved"]["jevCalls"] == 3
    step = r["steps"][0]
    assert conv(t["held"]) == conv(step)
    if "during_hold" in action:
        assert t["ack"] == {"partialSuccess": {}} and t["sha256"] == sha(pack(action["during_hold"]))
        assert t["before"]["at"] <= t["sent"] <= t["held"]["at"]
        assert not t["held"]["summary"]["isComplete"] and conv(t["before"]) != conv(t["held"])
        assert t["reply"] < t["written"]["at"] < t["after"]["at"] < step["end"]
        for k in ("written", "after"):
            assert t[k]["summary"]["scored"] and not t[k]["summary"]["isComplete"]
        assert t["early"]["http"] == 201 and t["early"]["response"]["data"]["case_id"] == step["cases"][0]["case_id"]
        assert step["cases"][0]["data"]["conversation"] == conv(step)
        assert step["status"]["counts"]["already_seen"] == 1
    else:
        assert conv(t["before"]) == conv(t["held"])


def verify(r, actions):
    n = r["id"]
    assert not r.get("error") and len(r["steps"]) == len(actions)
    cap = 5 if n in ("P45", "P46") else 2
    if "profile" in r:
        profile = "wide" if cap == 5 else "unmasked" if n in ("P49", "P50") else "profile"
        assert r["profile"] == sha((FIX / (profile + ".json")).read_bytes())
        assert r["max_state"] == (0 if n in ("P47", "P48") else 768)
    if n in ("P33", "P34"):
        timing(r, actions[0])
    offset, case, live, seen, delivered = 0, None, {}, {}, []
    samples = []
    replays = {}
    report = {"calls": len(r["calls"]), "live": [], "reviews": [], "skips": 0}
    for s, action in zip(r["steps"], actions):
        ev = s["event"]
        assert ev == action["event"] and offset == s["first_call"]
        offset = s["end_call"]
        group = r["calls"][s["first_call"]:offset]
        assert all(s["start"] < x["received"] < s["end"] for x in group)
        assert s["status"]["budget"]["spent"] == {"jevCalls": offset, "judgeTokens": 0}
        assert s["status"]["budget"]["reserved"]["jevCalls"] == 0
        if ev != "live":
            assert s["scores"] == live.get("rows", [])
        if ev in ("label", "manual"):
            assert not group
            case = check_review(s, action, live, case, n)
            report["reviews"].append([ev, s["http"], bool(case), bool(case and case["good"])])
            continue
        replay = ev != "live"
        raw = pack(action["body"])
        if replay:
            assert case and s["cases"] == [case]
            raw = raw.replace(b"@CASE@", case["case_id"].encode())
        assert sha(raw) == s["sha256"] and s["ack"] == {"partialSuccess": {}}
        if replay:
            delivered = []
        for body in [action["body"]] + ([action["during_hold"]] if "during_hold" in action else []):
            delivered.extend(body["resourceSpans"][0]["scopeSpans"][0]["spans"])
        index = {x["spanId"]: x for x in delivered}
        for x in delivered:
            assert x == index[x["spanId"]] and int(x["startTimeUnixNano"]) < int(x["endTimeUnixNano"])
            if "parentSpanId" in x:
                parent = index[x["parentSpanId"]]
                assert x["traceId"] == parent["traceId"]
                assert parent["startTimeUnixNano"] <= x["startTimeUnixNano"] < x["endTimeUnixNano"] <= parent["endTimeUnixNano"]
        assert Counter(x["spanId"] for x in delivered) == Counter(x["span_id"] for x in s["spans"])
        assert s["completed"]["isComplete"] and len(delivered) == s["completed"]["spanCount"]
        assert s["session"] == s["completed"]["sessionId"] == s["row"]["session_id"]
        assert s["row"]["lane"] == ("golden" if replay else "base")
        assert s["row"]["invocations"] == len(conv(s))
        roots = sorted({x["spanId"]: x for x in delivered if "parentSpanId" not in x}.values(),
                       key=lambda x: x["startTimeUnixNano"])
        assert ["genai-" + x["spanId"] for x in roots] == [x["invocation_id"] for x in conv(s)]
        for root, inv in zip(roots, conv(s)):
            expected_results = []
            for x in delivered:
                if x.get("parentSpanId") == root["spanId"]:
                    for attr in x["attributes"]:
                        if attr["key"] == "gen_ai.tool.call.result":
                            expected_results.append(json.loads(attr["value"]["stringValue"]))
            responses = inv["intermediate_data"].get("tool_responses", [])
            assert [x["response"] for x in responses] == expected_results
        rid = s["row"]["run_id"]
        assert rid == s["run"]["runId"] and s["run"]["spec"]["approach"] == ("golden" if replay else "online")
        assert all(m["runId"] == rid and m["evalSetItemId"] == s["session"] for m in s["results"])
        if not group:
            assert not replay and s["status"]["counts"]["already_seen"] == 1
            assert live["rows"] == s["scores"] and live["row"] == s["row"] and live["results"] == s["results"]
            live["current"] = conv(s)
            report["skips"] += 1
            continue
        assert s["row"]["jev_calls"] == len(group)
        fresh = [m for m in s["results"] if m["resultId"] not in seen]
        for m in s["results"]:
            assert seen.setdefault(m["resultId"], m) == m
        metrics = {m["evaluatorName"]: m for m in fresh}
        assert len(metrics) == len(fresh)
        assert set(metrics) == set(METRICS) | ({TRAJ} if replay and case["good"] else set())
        judged = conv(r["timing"]["before"]) if n == "P33" and not replay else conv(s)
        covered, values = validate_calls(n, group, judged, metrics, cap)
        wire = [q["sha256"] for q in group]
        if replay:
            assert rid != live["row"]["run_id"]
            if case["good"]:
                assert metrics[TRAJ]["score"] == 1
                values[TRAJ] = 1
            previous = case["data"]["scores"] if ev == "v2" else report["v2"]["scores"]
            report[ev] = check_replay(s, values, previous, "recorded" if ev == "v2" else "v2", case)
            report[ev]["wire"] = wire
            replays[ev] = conv(s)
        else:
            assert s["explain"]["run_id"] == rid
            assert all(x["judge"] and x["at_ms"] == s["row"]["at_ms"] for x in s["scores"])
            for rows in (s["scores"], s["explain"]["metrics"]):
                assert {x["metric"]: x.get("score") for x in rows} == {k: values.get(k) for k in METRICS}
            live = {"rows": s["scores"], "row": s["row"], "results": s["results"],
                    "values": values, "current": conv(s)}
            samples.append(judged)
            report["live"].append({"wire": wire, "coverage": covered, "scores": values,
                                   "judges": {x["metric"]: x["judge"] for x in s["scores"]}})
            if n == "P33":
                report["skips"] += 1
    assert offset == len(r["calls"])
    if case:
        d = case["data"]
        report["case"] = {"source": d["source"], "good": bool(case["good"]), "scores": d["scores"],
                          "truth": d["truth"], "turns": len(d["conversation"]),
                          "conversation": sha(pack(d["conversation"])),
                          "latest_window": d["conversation"] == live["current"][-20:]}
        # P25 retained the earlier case at the bound. Scores alone cannot identify the right pass.
        source = 0 if n == "P25" else -1
        origin = report["live"][source]
        report["case"]["same_as_score_window"] = samples[source][-20:] == d["conversation"]
        # Compare replay content independently of the deliberate new trace namespace.
        def content(items):
            return [{k: v for k, v in inv.items() if k != "invocation_id"} for inv in items]
        report["case"]["same_as_v2"] = content(replays["v2"]) == content(d["conversation"])
        assert d["scores"] == origin["scores"]
        report["different_wire"] = origin["wire"] != report["v2"]["wire"]
    else:
        assert n == "P12"
    return report


def matrix(folder, fixture, extension=False):
    schedule = load(FIX / fixture)
    meta = json.loads((folder / "run.json").read_text())
    assert meta["binary"] == BINARY and meta["helper"] == sha((PREV / "scripts/run.py").read_bytes())
    assert meta["schedules"] == sha((FIX / fixture).read_bytes())
    assert meta["recorded"] == len(schedule) and set(meta["ids"]) == set(schedule)
    assert {p.name for p in folder.glob("*.gz")} == {key+".json.gz" for key in schedule}
    assert meta["capture" if extension else "driver"] == sha((ROOT / "scripts/capture.py").read_bytes())
    if extension:
        assert meta["driver"] == sha((ROOT / "scripts/extra_capture.py").read_bytes())
    else:
        assert meta["profile"] == sha((FIX / "profile.json").read_bytes())
    out = {}
    for key, actions in schedule.items():
        r = load(folder / (key + ".json.gz"))
        assert r["id"] == key and meta["start"] <= r["started"] < r["finished"] <= meta["end"]
        try:
            out[key] = verify(r, actions)
        except Exception:
            print(folder.name, key, file=sys.stderr)
            raise
    return out


def cross(rows):
    def case(i):
        return rows[f"P{i:02}"]["case"]

    def live(i):
        return rows[f"P{i:02}"]["live"][0]["wire"]

    def replay(i):
        return rows[f"P{i:02}"]["v2"]["wire"]

    for i, j in [(1, 2), (3, 8), (28, 29), (33, 34), (35, 36), (37, 38), (39, 40), (41, 42)]:
        assert case(i)["conversation"] == case(j)["conversation"]
        assert live(i) != live(j) == replay(i) == replay(j)
    for a, b in [(1, 33), (2, 34), (4, 8), (5, 6), (6, 7), (8, 31), (8, 32), (20, 21), (22, 23), (43, 44)]:
        assert live(a) == live(b) and replay(a) == replay(b)
    assert case(5) == case(6) == case(7) and case(43) == case(44)
    assert case(9)["conversation"] == case(5)["conversation"] != case(1)["conversation"]
    assert case(10)["truth"] == {G: 0.9} and case(13)["truth"] == {U: 0.9}
    assert case(11)["truth"][G] == 0.2 and case(11)["scores"][G] == 0.9
    assert rows["P11"]["v2"]["before"] == 0.9
    assert [x[2] for x in rows["P12"]["reviews"]] == [False, True, False]
    assert case(14)["turns"] == 2 and case(14)["truth"][G] == 0.5
    assert case(25)["turns"] == case(26)["turns"] == 20 and not case(25)["latest_window"]
    assert case(26)["latest_window"] and case(25)["conversation"] != case(26)["conversation"]
    assert case(31)["conversation"] != case(32)["conversation"] == case(8)["conversation"]
    assert live(15) == replay(15) and live(16) != replay(16)
    for a, b in [(15, 45), (16, 46), (20, 47), (21, 48), (22, 49), (23, 50)]:
        assert case(a)["conversation"] == case(b)["conversation"] and live(a) != live(b)
    assert live(47) != live(48) and live(49) != live(50)
    assert live(30)[:1] == replay(30) and len(live(30)) == 2
    for i in (1, 2, 11):
        assert replay(i) == rows[f"P{i:02}"]["v3"]["wire"]


def classify(rows, ext):
    primary = json.loads((FIX / "oracle.json").read_text())["cases"]
    extra = json.loads((FIX / "extension-oracle.json").read_text())
    labels = {k: "unknown" if v[1] is None else "met" if v[1] == "amber" else "violated"
              for k, v in {**primary, **extra["ledger"]}.items()}
    for kind in ("update", "link"):
        fixture = extra[kind]
        for k, observed in fixture["observed"].items():
            labels[k] = "met" if observed == fixture["required"] else "violated"
            r = load(ext / (k + ".json.gz"))
            read = tools(r["steps"][-1]["cases"][0]["data"]["conversation"][-1])[0]
            assert read["name"] == "read_back"
            if k in ("P43", "P44"):
                assert "result" not in read
            else:
                assert read["result"]["state"] == observed
    assert set(labels) == set(rows)
    for k, v in rows.items():
        v["postcondition"] = labels[k]


def summarize(rows):
    outcomes = Counter()
    for row in rows.values():
        outcome = "no case" if "case" not in row else ("good" if row["case"]["good"] else "not good")
        outcomes[outcome + " / " + row["postcondition"]] += 1
    return {"schedules": len(rows), "calls": sum(x["calls"] for x in rows.values()),
            "skips": sum(x["skips"] for x in rows.values()),
            "live_calls": sum(len(s["wire"]) for r in rows.values() for s in r["live"]),
            "v2": dict(Counter(x["v2"]["verdict"] for x in rows.values() if "v2" in x)),
            "v3": dict(Counter(x["v3"]["verdict"] for x in rows.values() if "v3" in x)),
            "different_wire": [k for k, x in rows.items() if x.get("different_wire")],
            "case_differs_from_score_window": [k for k, x in rows.items() if "case" in x and not x["case"]["same_as_score_window"]],
            "case_differs_from_v2": [k for k, x in rows.items() if "case" in x and not x["case"]["same_as_v2"]],
            "case_differs_from_latest_window": [k for k, x in rows.items() if "case" in x and not x["case"]["latest_window"]],
            "reference_by_postcondition": dict(outcomes)}


if __name__ == "__main__":
    names = [("run01", "ext01"), ("run02", "ext02"), ("run03", "ext03"), ("replay", "ext-replay")]
    pairs = [(RAW / a, RAW / b, RAW / "context" / a) for a, b in names]
    if len(sys.argv) > 1:
        a, b, c = map(Path, sys.argv[1:])
        pairs = [(a, b, c)]
    common = None
    for a, b, c in pairs:
        primary = matrix(a, "schedules.json.gz")
        extension = matrix(b, "extension.json.gz", True)
        rows = {**primary, **extension}
        cross(rows)
        classify(rows, b)
        control = load(c / "P24.json.gz")
        assert control["reader_sha256"] == sha((ROOT / "scripts/context_check.py").read_bytes())
        assert control["binary"] == BINARY
        control_report = verify(control, load(FIX / "schedules.json.gz")["P24"])
        assert control_report == {k: v for k, v in rows["P24"].items() if k != "postcondition"}
        listing = control["steps"][1]
        with_doc, = control["with_context"]
        assert with_doc["case_id"] == listing["inputs"][0]["case_id"]
        assert with_doc["turns"] == [{**listing["inputs"][0]["turns"][0],
            "context": listing["cases"][0]["data"]["conversation"][0]["context"]}]
        current = {"primary": summarize(primary), "extension": summarize(extension), "all": summarize(rows),
                   "context_control_calls": len(control["calls"]), "scenarios": rows}
        assert common is None or current == common
        common = current
    print(json.dumps(common, sort_keys=True, indent=2))
