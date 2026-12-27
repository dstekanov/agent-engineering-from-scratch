"""Public OTLP, scripted review actions and replay templates. No hidden labels."""
import copy
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "005-ego-online-evaluation/scripts"))
from fixtures import attrs, compact, turn

MANUAL = {"event": "manual"}


def label(metric="grounded", verdict="agree", **values):
    return {"event": "label", "metric": "jev_" + metric, "verdict": verdict, **values}


def build(n):
    def one(i=1, outcome="ACCEPTED"):
        root, model, write = turn("source006", i)[:3]
        if outcome is None:
            return [root, model]
        for a in write["attributes"]:
            if a["key"] == "gen_ai.tool.call.result":
                a["value"]["stringValue"] = compact({"outcome": outcome, "item": i})
        return [root, model, write]

    denied = "DENIED - unchanged"
    fail = one(1, denied)
    batches = [one()]
    before, middle, after = [], [], [MANUAL]
    if n in (1, 3, 9, 10, 11, 12):
        result = one() if n == 3 else fail
        batches = [result[:2], result[2:]]
    if n in (2, 13):
        batches = [fail]
    if n == 4:
        batches.append(turn("source006")[-1:])
    if n in (5, 6, 7):
        batches = [one(outcome=None)]
    if n == 9:
        middle = [MANUAL]
    if n == 10:
        after = [label()]
    if n == 11:
        after = [label(verdict="disagree", score=0.2), MANUAL]
    if n == 12:
        after = [label(verdict="disagree"), label(), label(verdict="disagree")]
    if n == 13:
        after = [label("tool_use_appropriate")]
    if n == 14:
        middle = [label(verdict="disagree", score=0.2)]
        batches.append(one(2, denied))
    if n in (15, 16):
        pos = 1 if n == 15 else 5
        batches = [sum((one(i, None if i == pos else "ACCEPTED") for i in range(1, 6)), []),
                   one(pos, denied)[2:]]
    if n in (17, 18, 19):
        bad = one(1 if n == 19 else 2, denied)
        key = "ego.turn.pending" if n == 17 else "ego.input.truncated"
        bad[0]["attributes"].append({"key": key, "value": {"boolValue": True}})
        batches = [bad if n == 19 else one() + bad]
        if n == 19:
            after = [label(), MANUAL]
    if n in (20, 21):
        batches = [one(1, "audit " * 320 + ("DENIED" if n == 20 else "STORED"))]
    if n in (22, 23):
        batches = [one(1, ("DENIED" if n == 22 else "STORED") + "@example.invalid")]
    if n == 24:
        fail[0]["attributes"] += attrs({"ego.evidence.documents": compact([
            {"id": "fiction", "content": "ledger rule " * 150}])})
        batches = [fail]
    if n in (25, 26):
        first = sum((one(i) for i in range(1, 21)), [])
        if n == 25:
            middle = [MANUAL]
            batches = [first, one(21, denied)]
        else:
            batches = [first + one(21, denied)]
    if n == 27:
        before = [MANUAL]
    if n in (28, 29):
        read = turn("source006")[4]
        for a in read["attributes"]:
            if a["key"] == "gen_ai.tool.call.result":
                a["value"]["stringValue"] = compact({"item": 1, "outcome": "RESTORED amber"})
        batches = [fail, [read]] if n == 28 else [fail + [read]]
    if n == 30:
        batches = [one() + one(2, denied)]

    def export(spans, version):
        # Each replay is a separate session and trace namespace.
        spans = copy.deepcopy(spans)
        if version != "v1":
            from fixtures import ident
            for s in spans:
                for k in ("traceId", "spanId", "parentSpanId"):
                    if k in s:
                        s[k] = ident(version + s[k], len(s[k]))
            spans[0]["attributes"] += attrs({"ego.golden_case": "@CASE@"})
        return {"resourceSpans": [{"resource": {"attributes": attrs({
            "service.name": "fictional-ledger", "service.version": version, "ego.session_name": "p006-" + version
        })}, "scopeSpans": [{"scope": {"name": "synthetic.ledger"}, "spans": spans}]}]}

    actions = before + [{"event": "live", "body": export(batches[0], "v1")}] + middle
    actions += [{"event": "live", "body": export(batch, "v1")} for batch in batches[1:]] + after
    if n != 12:
        replay = sum(batches, [])
        if n in (25, 26, 30):
            replay = {25: replay[:60], 26: replay[-60:], 30: replay[:3]}[n]
        for version in (("v2", "v3") if n in (1, 2, 11) else ("v2",)):
            actions.append({"event": version, "body": export(replay, version)})
    return actions


if __name__ == "__main__":
    payload = {f"P{n:02}": build(n) for n in range(1, 31)}
    with Path(sys.argv[1]).open("xb") as out:
        out.write(gzip.compress(compact(payload).encode() + b"\n", mtime=0))
