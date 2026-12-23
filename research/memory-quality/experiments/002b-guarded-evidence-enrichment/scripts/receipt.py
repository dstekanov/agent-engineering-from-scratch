"""Replay in a new interpreter and compare published metrics byte for byte."""
import hashlib, json, subprocess, sys
from pathlib import Path

base = Path(__file__).resolve().parents[1]
report = {}
for reader, key in [("verify", "original"), ("reporting", "reporting")]:
    data = subprocess.check_output(
        [sys.executable, "-B", str(base / "scripts" / (reader + ".py"))], cwd=base
    )
    if data != (base / "results" / (key + ".json")).read_bytes():
        raise ValueError(key)
    report[key] = dict(
        sha256=hashlib.sha256(data).hexdigest(),
        match=True,
        reader="scripts/" + reader + ".py",
    )
a, b = [
    json.loads((base / "results" / (s + ".json")).read_bytes())
    for s in ["original", "reporting"]
]
pairs = a["compatibility"]["paired"]
simple = sum(x["runs"] for x in b["cases"].values())
waves = sum(x["rounds"] for x in b["waves"])
assert b["targets"] == simple + waves
report["requested"] = dict(
    simple=simple,
    waves=waves,
    compatibility_pairs=pairs,
    total=simple + waves + 2 * pairs,
)
report["additional"] = dict(
    admin=a["D"]["cases"]["E07"]["runs"],
    original_waves=sum(x["rounds"] for x in a["waves"]),
    handler_stores=a["boundary"]["runs"],
    other_complete=sum(
        a["attempts"][s]["completed"] for s in ("initial", "recovery", "indexing")
    ),
    serial_samples=sum(x["samples"] for x in a["benchmark"]),
    warmups=sum(x["warmup"] for x in a["benchmark"]),
)
report["attempts"] = dict(
    incomplete=len(b["incomplete"])
    + sum(len(a[x]["incomplete"]) for x in "ABD")
    + sum(x.get("incomplete", 0) for x in a["attempts"].values()),
    excluded_benchmark_stores=sum(
        a["attempts"][s]["completed"] + a["attempts"][s].get("invalid_crc", 0)
        for s in ("costs", "benchmark")
    ),
    raw_files=sum(p.is_file() for p in (base / "raw").rglob("*")),
)
print(json.dumps(report, indent=2, sort_keys=True))
