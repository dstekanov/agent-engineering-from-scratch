"""Emit only stock Go test identities, outcomes and timing. Never copy test output."""
import hashlib
import json
from pathlib import Path
import sys

raw = Path(sys.argv[1]).read_bytes()
events = [json.loads(line) for line in raw.splitlines()]
selected = []
for e in events:
    if e["Action"] in ("pass", "fail", "skip"):
        selected.append({k: e[k] for k in ("Time", "Package", "Test", "Action", "Elapsed") if k in e})
print(json.dumps({"source_sha256": hashlib.sha256(raw).hexdigest(), "outcomes": selected}, indent=2))
