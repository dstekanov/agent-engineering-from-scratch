"""Recount this UTC evening experiment from the CSV or its local raw directory."""
from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
import hashlib
from itertools import product
import json
from pathlib import Path
import sys


def verify(path):
    raw = path.is_dir()
    file = path / "comparison.csv" if raw else path
    histories = {"mixed": "abc", "previous": "ab", "current": "c", "empty": ""}
    offsets = {"UTC": 0, "west12": -12, "east14": 14, "syntheticWest": -23}
    pending = set(product(histories, offsets, "123", "AB", "12"))
    counts = Counter()
    templates = {}
    signatures = {}
    with file.open() as f:
        for row in csv.DictReader(f):
            h, z, rep, arm, n = (
                row[k] for k in ("history", "zone", "rep", "arm", "startup")
            )
            pending.remove((h, z, rep, arm, n))
            t = datetime.fromtimestamp(int(row["status_ms"]) / 1000, timezone.utc)
            local = t.astimezone(timezone(timedelta(hours=offsets[z])))
            assert int(row["relation"]) == (local.date() - t.date()).days
            midnight = t.replace(hour=0, minute=0, second=0, microsecond=0)
            d = int(midnight.timestamp()) * 1000
            fixture = {"a": (d - 2, 1, 7), "b": (d - 1, 1, 11), "c": (d, 1, 13)}
            records = [fixture[i] for i in histories[h]]
            assert (
                templates.setdefault(h, row["template_sha256"])
                == row["template_sha256"]
            )
            if raw:
                folder = path / f"{h}-{z}-{rep}-{arm}"
                item = json.loads((folder / f"{n}.json").read_text())
                stamp = (
                    (folder / f"{n}.log").read_text().split()[0].removeprefix("time=")
                )
                logged = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                assert (
                    logged.date() == local.date()
                    and logged.utcoffset() == local.utcoffset()
                )
                assert (
                    item["start"]
                    == int(row["start_ms"])
                    <= round(logged.timestamp() * 1000)
                    <= item["end"]
                    == int(row["status_ms"])
                )
                assert (
                    hashlib.sha256((path / f"{h}.db").read_bytes()).hexdigest()
                    == templates[h]
                )
                records = [
                    (r["at_ms"], r["jev_calls"], r["judge_tokens"])
                    for r in item["rows"]
                ]
                assert records == [fixture[i] for i in histories[h]]
                data = item["data"]
                spent = data["budget"].pop("spent")
                assert (spent["jevCalls"], spent["judgeTokens"]) == (
                    int(row["calls"]),
                    int(row["tokens"]),
                )
                assert data["sessionsScored24h"] == len(records) and data["budget"][
                    "senderShare"
                ] == float(row["share"])
                assert data == signatures.setdefault(h, data)
            assert float(row["share"]) == (0.5 if h == "mixed" else 1)
            assert int(row["rolling24h"]) == len(records)

            def total(date):
                eligible = [
                    r
                    for r in records
                    if datetime.fromtimestamp(r[0] / 1000, timezone.utc).date() >= date
                ]
                return tuple(sum(r[k] for r in eligible) for k in (1, 2))

            oracle = total(t.date())
            observed = int(row["calls"]), int(row["tokens"])
            assert oracle == (int(row["oracle_calls"]), int(row["oracle_tokens"]))
            assert observed == (oracle if arm == "B" else total(local.date()))
            counts[arm, "match" if oracle == observed else "mismatch"] += 1
    assert not pending and len(set(templates.values())) == 4
    print("192 readings verified", sorted(counts.items()))


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
