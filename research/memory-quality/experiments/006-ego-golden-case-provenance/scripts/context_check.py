"""P24 follow-up. Compare both REST views without altering the original driver."""
import gzip
import json
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
import capture

observe = capture.observe


def observe_both(r, actions, service):
    observe(r, actions, service)
    route = "/api/online/golden?replay=1&kind=ledger&context=1"
    r["with_context"] = capture.run.request(service[0], route)["data"]
    r["reader_sha256"] = capture.run.digest(Path(__file__).read_bytes())
    r["binary"] = capture.run.digest(binary.read_bytes())


if __name__ == "__main__":
    binary = Path(sys.argv[1]).resolve()
    capture.observe = observe_both
    actions = json.loads(gzip.decompress(capture.SCHEDULES.read_bytes()))["P24"]
    dirs = [Path(d) for d in sys.argv[2:]]
    for d in dirs:
        d.mkdir(parents=True)
    with ThreadPoolExecutor(3) as pool:
        jobs = [pool.submit(capture.capture, binary, d, "P24", actions) for d in dirs]
    if not all([job.result() for job in jobs]):
        raise SystemExit(1)
