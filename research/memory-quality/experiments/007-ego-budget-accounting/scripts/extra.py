"""Four registered supplementary trajectories using the frozen archive driver."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import sys

import record


def schedules():
    f = record.FIX
    extra = {}
    for target, source, actions in [
        ("09-exhaust", "01", "A1 restart"),
        ("10-judge", "07", "A1 kill restart"),
        ("11-ordered", "11-anchor", "A1 promote recalibrate B1 restart"),
        ("08-refused", "09-refuse", "A1 B1 restart C1"),
    ]:
        spec = deepcopy(f["arms"][source])
        spec["actions"] = actions.split()
        extra[target] = spec
    extra["09-exhaust"]["config"]["budget"]["jevCallsPerDay"] = 3
    extra["09-exhaust"]["faults"] = ["exhaust"]
    extra["10-judge"]["interrupt"] = 3
    del extra["11-ordered"]["simultaneous"]
    extra["08-refused"]["config"]["profiles"][0]["perDay"] = 1
    return {
        "schema": 2,
        "arms": extra,
        "bodies": {k: f["bodies"][k] for k in ("A1", "B1", "C1")},
    }


class RetryProvider(record.Provider):
    def response(self, body, family):
        if self.fault == "exhaust":
            return 503, {"error": "synthetic unavailable"}
        return super().response(body, family)


if __name__ == "__main__":
    if sys.argv[1] == "generate":
        print(json.dumps(schedules(), sort_keys=True, indent=2))
        sys.exit(0)
    binary, dest = [Path(k).resolve() for k in sys.argv[1:]]
    sha = record.digest(binary.read_bytes())
    if sha != "7ade4afe750586d1d39cf9195a88d5236bc20ea35f5f7019b44c77ad8f681381":
        raise ValueError("unreviewed build")
    record.INPUT = record.ROOT / "extra.json"
    record.FIX = json.loads(record.INPUT.read_bytes())
    record.Provider = RetryProvider
    wait = record.wait_for
    record.wait_for = lambda fn, seconds=45: wait(fn, 35 if seconds == 15 else seconds)
    dest.mkdir()
    with ThreadPoolExecutor(4) as pool:
        jobs = [
            pool.submit(record.capture, binary, dest, k, sha)
            for k in record.FIX["arms"]
        ]
    if not all([job.result() for job in jobs]):
        sys.exit(1)
