#!/usr/bin/env python3
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]; m=json.loads((root/'datasets/manifest.json').read_text())
for name,meta in m['files'].items():
 p=root/'datasets'/name; got=hashlib.sha256(p.read_bytes()).hexdigest()
 if got!=meta['sha256']: raise SystemExit(f'HASH MISMATCH {name}: {got} != {meta["sha256"]}')
 print(f'{name}: OK sha256={got} bytes={p.stat().st_size}')
print(f"cells={m['counts']['cells']} queries={m['counts']['queries']} dataset={m['dataset_id']}")
