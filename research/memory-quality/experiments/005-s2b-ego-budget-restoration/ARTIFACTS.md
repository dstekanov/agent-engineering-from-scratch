# 005-S2b · Evidence and reproduction

[Primary 005-S2 reproduction](../005-ego-online-evaluation/ARTIFACTS.md) · [control plan](PLAN.md) · [frozen inputs](inputs.json) · [driver](scripts/restart.py) · [input hashes](protocol.sha256) · [six captures](raw/first/) · [independent reader](scripts/check.py) · [receipt](receipt.json) · [manifest](files.sha256).

Frozen at 1b004ad. The [005 environment](../005-ego-online-evaluation/environment.json) matches this binary, OS, Python, Go, SQLite and provider configuration. Verified modules and binary SHA-256 before measurement. The original run used six workers and took 7.29 s wall, 0.54 s user and 0.47 s system. UTC timestamps and elapsed seconds are in each exclusive gzip record. Both restarts use the same temporary archive within a trajectory. No database, transport headers, credentials or private logs are retained. No failed measurement attempts or paid calls. One machine, no independent human replication.

From this directory, with Python assertions enabled, verify the inspected evidence without a server.

```sh
set -eu
scratch=$(mktemp -d)
shasum -a 256 -c files.sha256
shasum -a 256 -c protocol.sha256
python3 -B scripts/restart.py generate > "$scratch/inputs.json"
cmp inputs.json "$scratch/inputs.json"
python3 -B scripts/check.py > "$scratch/receipt.json"
cmp receipt.json "$scratch/receipt.json"
```

For a new recording, use the stock binary from the linked 005 build on the measured platform. The reader checks the measured executable hash. Start away from UTC hour boundaries so both passes share one run. Keep the command's output in a new directory.

```sh
python3 -B scripts/restart.py "$scratch/ego-bin" "$scratch/new"
python3 -B scripts/check.py "$scratch/new" > "$scratch/new.json"
cmp receipt.json "$scratch/new.json"
```
