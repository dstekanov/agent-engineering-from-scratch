"""Local binary comparison. Receives A source, A binary, B binary, fresh output path."""
from contextlib import ExitStack
from datetime import datetime, timezone
import csv
import hashlib
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
from zoneinfo import ZoneInfo


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        db.row_factory = sqlite3.Row
        return [
            dict(row)
            for row in db.execute("SELECT * FROM online_evals ORDER BY session_id")
        ]
    finally:
        db.close()


def launch(binary, folder, zone, restart):
    flags = ["addr", "otlp-addr", "otlp-grpc-addr", "health-addr"]
    with ExitStack() as stack:
        sockets = [stack.enter_context(socket.socket()) for _ in flags]
        for sock in sockets:
            sock.bind(("127.0.0.1", 0))
        ports = [s.getsockname()[1] for s in sockets]
    args = [
        binary,
        "serve",
        "--session-db",
        "sessions.db",
        "--online-config",
        "config.json",
    ]
    args.extend(f"--{key}=127.0.0.1:{n}" for key, n in zip(flags, ports))
    env = {"HOME": str(folder), "TZ": zone, "HTTPS_PROXY": "http://127.0.0.1:1"}
    start = time.time_ns() // 1000000
    with (folder / f"{restart}.log").open("xb") as log:
        proc = subprocess.Popen(args, cwd=folder, env=env, stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    raise RuntimeError("startup failure", folder)
                conn = http.client.HTTPConnection("127.0.0.1", ports[0], timeout=2)
                try:
                    conn.request("GET", "/api/online/status")
                    data = json.loads(conn.getresponse().read())["data"]
                    end = time.time_ns() // 1000000
                    break
                except ConnectionRefusedError:
                    time.sleep(0.025)
                finally:
                    conn.close()
            else:
                raise TimeoutError(folder)
        finally:
            proc.terminate()
            try:
                rc = proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                raise
    assert rc == 0
    return start, end, data


def compare(source, a, b, out):
    out.mkdir(mode=0o700)
    day = datetime.now(timezone.utc).date()
    seed = Path(__file__).resolve().with_name("seed_test.go")
    overlay = out / "overlay.json"
    overlay.write_text(
        json.dumps({"Replace": {"internal/api/seed008_test.go": str(seed)}})
    )
    subprocess.run(
        [
            "go",
            "test",
            "-count=1",
            "-overlay",
            overlay,
            "-run",
            "^TestSeed008$",
            "./internal/api",
        ],
        cwd=source,
        env=dict(os.environ, SEED008=str(out), DAY008=str(day)),
        check=True,
    )
    # Choose child TZs with a full hour of margin where feasible. Never move the clock.
    locations = {"UTC": "UTC", "west12": "Etc/GMT+12", "east14": "Pacific/Kiritimati"}
    hour = datetime.now(timezone.utc).hour
    if not 1 <= hour <= 22:
        raise ValueError("use a UTC slot between 01:00 and 23:00")
    if hour >= 11 or hour < 10:
        key, offset = (
            ("syntheticWest", "-23") if hour >= 11 else ("syntheticEast", "23")
        )
        zonefile = out / "zones.txt"
        zonefile.write_text(f"Zone {key} {offset}:00 - SYN\n")
        subprocess.run(["zic", "-d", out, zonefile], check=True)
        locations[key] = str(out / key)
    config = {
        "budget": {"judgeTokensPerDay": 100000, "jevCallsPerDay": 12},
        "profiles": [{"kind": "rca", "evaluators": [{"name": "jev_response_kind"}]}],
    }
    meta = {
        "day": str(day),
        "a": digest(a),
        "b": digest(b),
        "seed": digest(seed),
        "runner": digest(Path(__file__)),
        "config": config,
    }
    (out / "inputs.json").write_text(json.dumps(meta, indent=2))
    day_ms = 86400000
    with (out / "comparison.csv").open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "history,zone,relation,rep,arm,startup,start_ms,status_ms,oracle_calls,oracle_tokens,calls,tokens,share,rolling24h,template_sha256".split(
                ","
            )
        )
        for history in ("mixed", "empty", "previous", "current"):
            template = out / (history + ".db")
            evidence = rows(template)
            for key, zone in locations.items():
                if key.startswith("synthetic"):
                    with open(zone, "rb") as handle:
                        tz = ZoneInfo.from_file(handle)
                else:
                    tz = ZoneInfo(zone)

                def local_date(t):
                    return (
                        datetime.fromtimestamp(t / 1000, tz).date().toordinal()
                        - datetime(1970, 1, 1).toordinal()
                    )

                for rep in range(1, 4):
                    for arm, binary in [("A", a), ("B", b)]:
                        folder = out / f"{history}-{key}-{rep}-{arm}"
                        folder.mkdir()
                        path = folder / "sessions.db"
                        shutil.copyfile(template, path)
                        assert digest(path) == digest(template)
                        (folder / "config.json").write_text(json.dumps(config))
                        for restart in (1, 2):
                            start, end, data = launch(binary, folder, zone, restart)
                            actual = rows(path)
                            budget = data["budget"]
                            (folder / f"{restart}.json").write_text(
                                json.dumps(
                                    dict(start=start, end=end, data=data, rows=actual)
                                )
                            )
                            assert (
                                actual == evidence
                                and not data["counts"]
                                and not data["queue"]
                            )
                            assert not any(budget["reserved"].values()) and budget[
                                "day"
                            ] == str(day)
                            assert (
                                datetime.fromtimestamp(
                                    start / 1000, timezone.utc
                                ).date()
                                == day
                            )
                            assert end // day_ms == start // day_ms and local_date(
                                start
                            ) == local_date(end)
                            assert all(row["at_ms"] <= start for row in actual)
                            rel = local_date(start) - start // day_ms
                            today = [
                                r
                                for r in actual
                                if r["at_ms"] // day_ms == start // day_ms
                            ]
                            want = [
                                sum(r[k] for r in today)
                                for k in ("jev_calls", "judge_tokens")
                            ]
                            got = [
                                budget["spent"][k] for k in ("jevCalls", "judgeTokens")
                            ]
                            writer.writerow(
                                [
                                    history,
                                    key,
                                    rel,
                                    rep,
                                    arm,
                                    restart,
                                    start,
                                    end,
                                    *want,
                                    *got,
                                    budget["senderShare"],
                                    data["sessionsScored24h"],
                                    digest(template),
                                ]
                            )
                            f.flush()


if __name__ == "__main__":
    compare(*(Path(p).resolve() for p in sys.argv[1:]))
