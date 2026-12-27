"""Generate the fixed BR matrix and synthetic HTTP exports without contacting EGO."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "005-ego-online-evaluation/scripts"))
import fixtures as otlp  # noqa: E402


def batch(code):
    label = code[0]
    kind = {"X": "unused", "P": "parcel"}.get(label, "ledger")
    spans = []
    for index in code[1:]:
        parts = otlp.turn("007-" + label, int(index) if index != "L" else 1)
        spans.extend(parts[:3] if index != "L" else parts[-1:])
    for s in spans:
        for a in s["attributes"]:
            if a["key"] == "gen_ai.agent.name":
                a["value"]["stringValue"] = kind
            elif a["key"] in ("gen_ai.input.messages", "gen_ai.output.messages"):
                t = a["value"]["stringValue"]
                a["value"]["stringValue"] = t.replace(
                    "Save amber", label + " save amber"
                ).replace("Item ", label + " item ")
    if label in "GIJK" or code == "H2":
        spans[0]["attributes"] += otlp.attrs({"ego.golden_case": "@CASE@"})
    attrs = {
        "ego.session_name": "br-" + label,
        "tenant.id": "demo",
        "service.name": "synthetic",
        "service.version": "v2" if label in "GIJK" else "v1",
    }
    return {
        "resourceSpans": [
            {
                "resource": {"attributes": otlp.attrs(attrs)},
                "scopeSpans": [{"scope": {"name": "synthetic"}, "spans": spans}],
            }
        ]
    }


arms = {}
bodies = {}


def arm(name, actions, calls=100, tokens=0, window=4, daily=0, share=1, **options):
    metrics = [{"name": "jev_grounded", "threshold": 0.5}]
    if tokens:
        metrics.append({"name": "hallucinations_v1", "numSamples": 1, "threshold": 0.5})
    profiles = [
        {"kind": k, "maxInvocations": window, "perDay": daily, "evaluators": metrics}
        for k in ("ledger", "parcel")
    ]
    cfg = {
        "profiles": profiles,
        "sampling": {
            "perKindPerHour": 80,
            "boostPerKindPerHour": 80,
            "trivial": {"disabled": True},
        },
        "detector": {"minDrop": 0.1, "every": "4s" if options.get("anchor") else "1h"},
        "findings": {"enabled": False, "minScore": 0.7},
        "golden": {"enabled": True, "maxCases": options.get("cases", 20)},
        "budget": {
            "jevCallsPerDay": calls,
            "judgeTokensPerDay": tokens,
            "senderShare": share,
        },
    }
    if options.get("sweep"):
        cfg["findings"].update(enabled=True, minScore=0.95, minSessions=1)
    if options.get("rate"):
        cfg["sampling"]["perKindPerHour"] = 1
    actions = actions.split()
    for op in actions:
        if op[0].isupper():
            bodies[op] = batch(op)
    arms[name] = dict(config=cfg, actions=actions, **options)


arm("01", "A1 restart")
arm("02", "A1 B1 C1 restart")
arm("02-split", "A1 B12 restart")
arm("02-heavy", "A1 B12 C123 restart")
arm("03", "A1 A2 restart")
arm("04", "A1 A2 A3 A4 restart")
arm("04-check", "A1 A2 restart A3 A4 restart")
arm("05", "A1 B1 X1 AL A2 restart")
arm("05-split", "A1 B1 X1 AL C12 restart")
arm("06", "A1 A2 A3 A4 restart", window=2)
arm("07", "A1 A2 restart", tokens=50000)
arm("07-split", "A1 B12 restart", tokens=50000)
arm("07-absent", "A1 restart", tokens=50000, usage=0)
arm("08", "A1 A2 P1 B1 restart C1", senders=True, share=0)
arm("08-profile", "A1 P1 restart", calls=3)
arm("09", "A1 B1 C1 D1 restart", faults=["400", "empty", "retry", "ok"])
arm("09-refuse", "A1 restart", calls=2)
arm("10", "A1 kill restart", interrupt=1)
arm("10-partial", "A12 kill restart", interrupt=2)
arm("10-committed", "A1 kill restart")
arm("11", "A1 B1 C1 D1 restart", calls=3, overlap=True)
arm("11-serial", "A1 B1 C1 D1 restart", calls=3)
arm("11-anchor", "A1 promote B1 restart", anchor=True, simultaneous=True, calls=5)
arm("12", "A1 restart east west utc")
arm("12-boundary", "A1 B1 rollover restart C1 restart west utc", midnight=True)
arm("13", "A1 A2 restart restart B1 restart restart")
for side, r in [("a", ""), ("b", "restart")]:
    arm("14-cold-" + side, f"A1 A2 A3 {r} P1", calls=6)
    arm(
        "08-tokens-" + side,
        f"B1 A1 A2 {r} D1",
        tokens=24000,
        usage=2000,
        share=0,
        senders=True,
    )
    arm("08-rate-" + side, f"A1 {r} D1", rate=True)
    arm("14-" + side, f"A1 A2 A3 {r} D1", calls=6)
    arm("14-small-" + side, f"A1 A2 {r} D1", calls=3)
    arm("14-split-" + side, f"A1 B12 C123 {r} D1", calls=6)
    arm("14-token-" + side, f"A1 A2 {r} D1", tokens=12000, usage=2000)
    arm("08-share-" + side, f"B1 A1 A2 A3 {r} D1", calls=12, share=0, senders=True)
    arm("08-day-" + side, f"A1 A2 {r} D1", daily=2)
arm("15-sweep", "A1 sweep restart", tokens=50000, sweep=True)
arm("15-quota", "A1 promote G1 I1 J1 restart K1", cases=1)
arm("15", "A12 promote G1 G2 restart")
arm("15-add", "A12 promote H1 H2 restart")
arm("15-gate", "A12 promote G1 restart", daily=1, calls=3)
arm("15-anchor", "A1 promote recalibrate restart", anchor=True, tokens=50000)
arm("15-upload", "A1 upload upload restart upload", tokens=50000)
bodies["U1"] = batch("U1")
arm("16", "A1 B1 preview purge restart", tokens=50000)
arm("16-inflight", "A1 restart", tokens=50000, erase=True)
arm("16-retain", "A1 expire restart X1 pruned restart", retention=True)
print(
    json.dumps({"schema": 1, "arms": arms, "bodies": bodies}, indent=2, sort_keys=True)
)
