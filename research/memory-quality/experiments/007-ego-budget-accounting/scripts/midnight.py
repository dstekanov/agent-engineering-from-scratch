"""Coordinate four isolated archives at one real UTC boundary. Never set a clock."""

import concurrent.futures
import datetime
from pathlib import Path
import subprocess
import sys
import time

if __name__ == "__main__":
    local_binary, clean_binary, clean_driver, dest = [
        Path(p).resolve() for p in sys.argv[1:]
    ]
    start = datetime.datetime.now(datetime.timezone.utc)
    trigger = start.replace(hour=23, minute=59, second=30, microsecond=0)
    if start >= trigger:
        raise ValueError("launch earlier in the UTC day")
    dest.mkdir()
    print("Waiting for", trigger.isoformat(), flush=True)
    time.sleep((trigger - start).total_seconds())

    def measure(label):
        fresh = label == "replay"
        driver = clean_driver if fresh else Path(__file__).with_name("record.py")
        binary = clean_binary if fresh else local_binary
        return subprocess.run(
            [sys.executable, "-B", driver, binary, dest / label, "12-boundary"]
        ).returncode

    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(measure, ("run01", "run02", "run03", "replay")))
    sys.exit(max(codes))
