"""Offline accounting reconstruction. No capture imports, network or database."""

from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo
import gzip
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
PIN = "fdbc73d32bfe246192941e6fba7fc374e4cdd0d1"
BINARY = "7ade4afe750586d1d39cf9195a88d5236bc20ea35f5f7019b44c77ad8f681381"
FIRST_DRIVER = "485f04d9f7bad4b5e893a4b29e99d23c2585fe318c049a68db39084f96133186"
RUNS = ("run01", "run02", "run03", "replay")
RESTART = {"restart", "east", "west", "utc"}


def digest(raw):
    return sha256(raw).hexdigest()


def pack(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()


def units(o):
    return [o["jevCalls"], o["judgeTokens"]]


def subtract(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def costs(rows):
    return [sum(x[k] for x in rows) for k in ("jev_calls", "judge_tokens")]


def load(path):
    with gzip.open(path) as stream:
        return json.load(stream)


def totals(dispatches):
    return [
        sum(c["family"] == "jev" for c in dispatches),
        sum(c["reported"] or 0 for c in dispatches),
    ]


def restore(s, date):
    present = [
        x
        for x in s["rows"]
        if datetime.fromtimestamp(x["at_ms"] / 1000, timezone.utc).date() >= date
    ]
    amount = costs(present)
    for pair in s["state"]:
        if pair["key"] == "findings_spent":
            day, n = pair["value"].split(":")
            if day == s["budget"]["day"]:
                amount[1] += int(n)
    return amount


def wire(record):
    out = []
    for i, c in enumerate(record["calls"], 1):
        assert c["id"] == i and digest(c["body"].encode()) == c["sha256"]
        assert (
            record["started"]
            <= c["received"]
            <= c.get("sending", c.get("withheld"))
            <= record["finished"]
        )
        body = json.loads(c["body"])
        if "questions" in body:
            assert c["family"] == "jev" and body["model"] == "fixture-v1"
            match = re.match(
                r"([A-Z]) save amber for item (\d+)", body["state"]["user_input"]
            )
            label, turn = match.groups()
            success = "grounded" in c.get("reply", {}).get("answers", {})
            reported = None
        else:
            assert c["family"] == "judge" and "contents" in body
            # Only one synthetic session contributes to any one judge prompt.
            labels = set(
                re.findall(
                    r"\b([A-Z]) (?:save amber|item [0-9])",
                    body["contents"][0]["parts"][0]["text"],
                )
            )
            assert len(labels) == 1
            label, turn = labels.pop(), None
            reported = (
                c.get("reply", {}).get("usageMetadata", {}).get("totalTokenCount")
            )
            success = bool(c.get("reply", {}).get("candidates"))
        assert c["labels"] == [label]
        kind = "live"
        if c["op"] == "upload":
            kind = "interactive"
        elif c["op"] == "sweep":
            kind = "findings"
        elif c["op"] == "recalibrate" or (
            record["id"] == "11-anchor" and label == "A" and c["op"] == "B1"
        ):
            kind = "anchor"
        elif label in "GIJK" or c["op"] == "H2":
            kind = "golden"
        out.append(
            dict(
                request=i,
                sha256=c["sha256"],
                count=1,
                label=label,
                turn=int(turn) if turn else None,
                family=c["family"],
                path=kind,
                received=c["received"],
                sending=c.get("sending"),
                http=c.get("http"),
                answer=success,
                reported=reported,
            )
        )
    return out


def inputs(record, spec, fixtures):
    traces = defaultdict(set)
    labels = {}
    expected = [a for a in spec["actions"] if a[0].isupper()]
    if "error" not in record:
        assert [b["op"] for b in record["ingest"]] == expected
    for item in record["ingest"]:
        op = item["op"]
        body = fixtures["bodies"][op]
        raw = pack(body).replace(b"@CASE@", item["case"].encode())
        assert item["sha256"] == digest(raw) and item["ack"] == {"partialSuccess": {}}
        assert item["at"] <= item["received"]
        who = item["sender"]
        assert who == (
            ("south" if op[0] == "B" else "north") if spec.get("senders") else ""
        )
        labels[op[0]] = (who + ":demo:" if who else "") + "br-" + op[0]
        spans = body["resourceSpans"][0]["scopeSpans"][0]["spans"]
        traces[op[0]].update(x["traceId"] for x in spans)
    if record["uploads"]:
        tr = fixtures["bodies"]["U1"]["resourceSpans"][0]["scopeSpans"][0]["spans"][0][
            "traceId"
        ]
        labels["U"] = tr
        traces["U"].add(tr)
    return labels, traces


def read(path, fx, fixture_sha, driver, ledger):
    r = load(path)
    name = r["id"]
    assert path.name == name + ".json.gz" and path.parent.name == r["run"]
    spec = fx["arms"][name]
    assert (r["revision"], r["binary"], r["fixture"], r["driver"], r["arm"]) == (
        PIN,
        BINARY,
        fixture_sha,
        driver,
        digest(pack(spec)),
    )
    assert all(e["rc"] == (-9 if e["hard"] else 0) for e in r["exits"])
    labels, traces = inputs(r, spec, fx)
    calls = wire(r)
    steps = r["states"]
    if "error" not in r:
        ops = [
            x["op"]
            for x in steps
            if not x["op"].startswith("held-")
            and x["op"] not in ("cold", "queued", "two-inflight")
        ]
        planned = [
            op
            for op in spec["actions"]
            if op != "kill"
            and not (spec.get("overlap") and op in ("B1", "C1", "D1"))
            and not (spec.get("interrupt") and op[0].isupper())
        ]
        assert ops == planned
    assert steps[0]["op"] == "cold" and steps[-1]["n"] == len(calls)
    assert len(r["exits"]) == 1 + sum(s["op"] in RESTART for s in steps)
    previous = steps[0]
    start = 0
    checkpoints = []
    settled = []
    history = []
    for ix, s in enumerate(steps):
        op = s["op"]
        meter = s["budget"]
        spent, reserved = map(units, [meter["spent"], meter["reserved"]])
        bounds = spec["config"]["budget"]
        caps = [bounds["jevCallsPerDay"], bounds["judgeTokensPerDay"]]
        assert [
            meter["caps"][k] for k in ("jevCallsPerDay", "judgeTokensPerDay")
        ] == caps
        assert r["started"] <= previous["at"] <= s["at"] <= r["finished"]
        assert meter["day"] == s["at"][:10]
        assert 0 <= start <= s["n"] <= len(calls)
        if s["n"]:
            assert calls[s["n"] - 1]["received"] <= s["at"]
        held = op.startswith("held-") or op in ("queued", "two-inflight")
        if held:
            assert reserved[0] > 0 and calls[s["n"] - 1]["received"] <= s["at"]
            assert s["at"] < (calls[s["n"] - 1]["sending"] or r["finished"])
            history.append(ix)
            continue
        assert reserved == [0, 0]
        group = calls[start : s["n"]]
        newids = {x["result_id"] for x in s["results"]} - {
            x["result_id"] for x in previous["results"]
        }
        new = [x for x in s["results"] if x["result_id"] in newids]
        assert len(new) == len(newids)
        seen = set()
        for row in s["rows"]:
            sid = row["session_id"]
            letter = sid[-1]
            assert labels[letter] == sid and sid not in seen
            seen.add(sid)
            assert row["trace_id"] in traces[letter] and row["profile"] == (
                "parcel" if letter == "P" else "ledger"
            )
            assert row["tenant"] == (
                sid.split(":")[0] + "/demo" if ":" in sid else "demo"
            )
        result_keys = set()
        for res in s["results"]:
            assert res["result_id"] not in result_keys and res["run_id"]
            result_keys.add(res["result_id"])
            assert res["trace_id"] in set().union(*traces.values())
        at = datetime.fromisoformat(s["at"])
        local_date = at.astimezone(ZoneInfo(s["zone"])).date()
        utc_basis = restore(s, at.date())
        if op in RESTART:
            assert s["rows"] == previous["rows"] and not new
            if not spec.get("retention"):
                assert s["results"] == previous["results"]
            assert spent == restore(s, local_date) and s["interactive"] == 0
            if spec.get("interrupt"):
                assert not s["results"] and all(
                    x["sending"] is None or x["http"] == 200 for x in group
                )
            else:
                assert not group
        else:
            if previous["budget"]["day"] == meter["day"]:
                delta = subtract(spent, units(previous["budget"]["spent"]))
                assert delta == totals(
                    [c for c in group if c["path"] != "interactive"]
                ), (name, op, delta)
            assert (
                s["interactive"] - previous["interactive"]
                == totals([c for c in group if c["path"] == "interactive"])[1]
            )
        for c in group:
            label = c["label"]
            sid = labels[label]
            route = c["path"]
            profile = {"interactive": None, "findings": None}.get(
                route, "parcel" if label == "P" else "ledger"
            )
            joined = [v for v in new if v["eval_set_item_id"] == sid]
            if (
                route in ("anchor", "findings")
                or spec.get("interrupt")
                or spec.get("erase")
            ):
                assert not joined
            else:
                assert joined and all(v["trace_id"] in traces[label] for v in joined)
                assert len({v["run_id"] for v in joined}) == 1
            c.update(
                session=sid,
                profile=profile,
                observed_state=ix,
                held_states=history,
                run_id=joined[0]["run_id"] if joined else None,
                result_ids=[x["result_id"] for x in joined],
            )
        # Session costs are checked against attempts, never against the result count.
        for label in {c["label"] for c in group if c["path"] in ("live", "golden")}:
            if spec.get("interrupt") or spec.get("erase"):
                continue
            sid = labels[label]
            original = [x for x in previous["rows"] if x["session_id"] == sid]
            curr = [x for x in s["rows"] if x["session_id"] == sid]
            assert len(curr) == 1
            actual = costs(curr)
            if name == "15-add" and op == "H2":
                actual = subtract(actual, costs(original))
            scored = [
                c
                for c in group
                if c["label"] == label and c["path"] in ("live", "golden")
            ]
            assert actual == totals(scored)
            if not name.startswith("09"):
                n = curr[0]["invocations"]
                turns = [c["turn"] for c in scored if c["family"] == "jev"]
                assert sorted(turns) == list(
                    range(
                        max(1, n - spec["config"]["profiles"][0]["maxInvocations"] + 1),
                        n + 1,
                    )
                )
        skips = [
            k
            for k, v in s["counts"].items()
            if v > previous["counts"].get(k, 0)
            and not k.startswith(
                ("sampled_", "golden_replayed", "golden_on_live_session")
            )
        ]
        headroom = subtract(subtract(caps, spent), reserved)
        if op not in RESTART:
            settled.extend(c for c in group if c["path"] != "interactive")
        eligible = [c for c in settled if c["received"][:10] == meter["day"]]
        # Dispatch-day reference. Policy exceptions are explained in the report.
        wire_day = totals(eligible)
        point = dict(
            day_dispatch_cost=wire_day,
            versus_dispatch=subtract(spent, wire_day),
            reservations=[units(steps[i]["budget"]["reserved"]) for i in history],
            op=op,
            wire=s["n"],
            spent=spent,
            rows=costs(s["rows"]),
            history=len(s["results"]),
            interactive=s["interactive"],
            headroom=headroom,
            skips=sorted(skips),
        )
        if op in RESTART:
            # Calls made by an anchor are intentionally transient, even when settled.
            transient = sum(
                c["path"] == "anchor" and c["family"] == "jev" for c in eligible
            )
            expected = [wire_day[0] - transient, wire_day[1]]
            point.update(
                after_anchor_exception=expected,
                versus_adjusted=subtract(spent, expected),
                change=subtract(spent, units(previous["budget"]["spent"])),
                utc_rows_plus_extra=utc_basis,
                delta_utc=subtract(spent, utc_basis),
            )
        checkpoints.append(point)
        previous, start, history = s, s["n"], []
    assert start == len(calls)
    if name not in ("12", "12-boundary"):
        assert len({s["budget"]["day"] for s in steps}) == 1
    ledger.append(
        dict(
            collection=r["run"],
            arm=name,
            fixture=r["fixture"],
            record=digest(path.read_bytes()),
            meters=[
                dict(
                    index=i,
                    at=s["at"],
                    op=s["op"],
                    spent=units(s["budget"]["spent"]),
                    reserved=units(s["budget"]["reserved"]),
                    wire=s["n"],
                )
                for i, s in enumerate(steps)
            ],
            traces={k: sorted(v) for k, v in traces.items()},
            dispatches=calls,
        )
    )
    result = dict(
        jev=totals(calls)[0],
        judge=len(calls) - totals(calls)[0],
        reported=totals(calls)[1],
        answers=sum(c["answer"] for c in calls),
        points=checkpoints,
    )
    if "error" in r:
        result["partial"] = r["error"]
    return result, r


def controls(records):
    def state(arm, op):
        return next(s for s in records[arm]["states"] if s["op"] == op)

    def reserve(arm, op):
        return units(state(arm, op)["budget"]["reserved"])

    assert state("05", "AL")["counts"]["already_seen"] == 1
    assert state("05", "X1")["counts"]["no_profile"] == 1
    assert [x["invocations"] for x in state("06", "A4")["rows"]] == [4]
    assert reserve("07", "held-A1") == [3, 4000] and reserve("07", "held-A2") == [
        1,
        200,
    ]
    assert state("08", "restart")["budget"]["senderShare"] == 0.5
    assert reserve("08", "held-P1") == [3, 0] and reserve("08", "held-B1") == [1, 0]
    assert state("08-profile", "P1")["counts"]["budget"] == 1
    assert [c["http"] for c in records["09"]["calls"]] == [400, 200, 503, 200, 200]
    assert [x["status"] for x in state("09", "restart")["results"]] == [
        "errored"
    ] * 2 + ["passed"] * 2
    assert (
        not records["09-refuse"]["calls"]
        and state("09-refuse", "A1")["counts"]["budget"] == 1
    )
    for arm in ("10", "10-partial", "10-committed"):
        assert records[arm]["exits"][0]["hard"]
    assert len(records["10-partial"]["calls"]) == 2
    assert [c.get("http") for c in records["10-partial"]["calls"]] == [200, None]
    assert state("11", "queued")["queue"] == 3 and state("11", "queued")["n"] == 1
    assert reserve("11-anchor", "two-inflight") == [2, 0]
    held = state("11-anchor", "two-inflight")["at"]
    assert all(
        c["received"] <= held < c["sending"] for c in records["11-anchor"]["calls"][1:]
    )
    for arm in ("11", "11-serial"):
        assert len({c["labels"][0] for c in records[arm]["calls"]}) == 3
        assert records[arm]["states"][-2]["counts"]["budget"] == 1
    assert [x["http"] for x in records["15-upload"]["uploads"]] == [200, 429, 200]
    assert records["15-sweep"]["sweep"]["written"] == 1
    assert state("15-quota", "K1")["counts"]["golden_daily_cap"] == 1
    assert state("15-gate", "G1")["counts"]["budget"] == 1
    assert state("16", "preview")["rows"] == state("16", "B1")["rows"]
    assert [x["result"]["scores"] for x in records["16"]["purges"]] == [2, 2]
    assert {"session_id": "br-A"} in state("16-retain", "expire")["sessions"]
    assert {"session_id": "br-A"} not in state("16-retain", "pruned")["sessions"]
    assert not state("16-retain", "pruned")["results"]
    if "12-boundary" in records:
        before = state("12-boundary", "held-B1")
        after = state("12-boundary", "held-after-midnight")
        assert before["budget"]["day"] < after["budget"]["day"]
        crossing = records["12-boundary"]["calls"][1]
        assert crossing["received"] < before["at"] < after["at"] < crossing["sending"]
        completed = state("12-boundary", "B1")
        assert completed["budget"]["day"] == after["budget"]["day"]
        assert all(
            datetime.fromtimestamp(x["at_ms"] / 1000, timezone.utc).date().isoformat()
            == before["budget"]["day"]
            for x in completed["rows"]
        )
        assert units(completed["budget"]["spent"]) == [0, 0]
        assert reserve("12-boundary", "held-B1") == reserve(
            "12-boundary", "held-after-midnight"
        )
    if "11-ordered" in records:
        assert sorted(c["sha256"] for c in records["11-anchor"]["calls"]) == sorted(
            c["sha256"] for c in records["11-ordered"]["calls"]
        )
        assert state("11-ordered", "B1")["budget"] == state("11-anchor", "B1")["budget"]
        assert [x.get("http") for x in records["10-judge"]["calls"]] == [200, 200, None]
        assert [x.get("http") for x in records["09-exhaust"]["calls"]] == [503] * 5
        assert state("09-exhaust", "restart")["results"][0]["status"] == "errored"
        assert state("08-refused", "B1")["counts"]["daily_cap"] == 1
        assert state("08-refused", "C1")["counts"]["budget"] == 1
    pairs = {}
    for a in sorted(x for x in records if x.endswith("-a")):
        key = a[:-2]
        left, right = records[a], records[key + "-b"]
        assert [x["sender"] for x in left["ingest"]] == [
            x["sender"] for x in right["ingest"]
        ]
        assert [x["sha256"] for x in left["ingest"]] == [
            x["sha256"] for x in right["ingest"]
        ]
        assert (
            left["states"][0]["budget"]["caps"] == right["states"][0]["budget"]["caps"]
        )
        pre = left["states"][-2]
        index = next(i for i, s in enumerate(right["states"]) if s["op"] == "restart")
        restored = right["states"][index]
        assert pre["budget"] == right["states"][index - 1]["budget"]
        assert pre["n"] == restored["n"]
        assert pre["n"] == left["states"][-1]["n"]
        assert pre["profiles"] == restored["profiles"]
        assert [
            {k: v for k, v in x.items() if k not in ("at_ms", "run_id")}
            for x in pre["rows"]
        ] == [
            {k: v for k, v in x.items() if k not in ("at_ms", "run_id")}
            for x in restored["rows"]
        ]
        assert [c["sha256"] for c in left["calls"]] == [
            c["sha256"] for c in right["calls"][: pre["n"]]
        ]
        reason = {"08-rate": "rate", "08-day": "daily_cap"}.get(key, "budget")
        assert left["states"][-1]["counts"][reason] == 1
        extra = right["calls"][pre["n"] :]
        if not extra:
            assert right["states"][-1]["counts"][reason] == 1
        else:
            assert all(c["http"] == 200 for c in extra)
        pairs[key] = dict(
            control_skip=reason,
            before=units(pre["budget"]["spent"]),
            restored=units(restored["budget"]["spent"]),
            probe_http=[0, len(extra)],
            extra_jev=sum(c["family"] == "jev" for c in extra),
            extra_tokens=sum(
                c.get("reply", {}).get("usageMetadata", {}).get("totalTokenCount", 0)
                for c in extra
            ),
        )
    return pairs


def collection(folder, ledger, first=False, boundary=None, extra=None):
    content = (
        gzip.open(ROOT / "raw/first-fixtures.json.gz").read()
        if first
        else (ROOT / "fixtures.json").read_bytes()
    )
    fx = json.loads(content)
    driver = (
        FIRST_DRIVER if first else digest((ROOT / "scripts/record.py").read_bytes())
    )
    files = sorted(folder.glob("*.json.gz"))
    assert {f.name for f in files} == {
        n + ".json.gz" for n, v in fx["arms"].items() if not v.get("midnight")
    }
    if boundary is not None:
        files.append(boundary / "12-boundary.json.gz")
    matrix = {}
    records = {}
    for p in files:
        try:
            stats, record = read(p, fx, digest(content), driver, ledger)
        except Exception:
            print("Check failed:", p.parent.name, p.name, file=sys.stderr)
            raise
        matrix[record["id"]] = stats
        records[record["id"]] = record
    if extra is not None:
        overlay = (ROOT / "extra.json").read_bytes()
        extra_fx = json.loads(overlay)
        for arm in extra_fx["arms"]:
            matrix[arm], records[arm] = read(
                extra / (arm + ".json.gz"), extra_fx, digest(overlay), driver, ledger
            )
    partial = {k for k, v in matrix.items() if "partial" in v}
    assert partial == ({"05", "05-split", "16-retain"} if first else set())
    return dict(arms=matrix, pairs={} if first else controls(records))


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    raw = ROOT / "raw"
    ledger = []
    if len(sys.argv) > 1 and sys.argv[1] == "matrix":
        matrix = collection(
            Path(sys.argv[2]),
            ledger,
            extra=Path(sys.argv[3]) if len(sys.argv) > 3 else None,
            boundary=Path(sys.argv[4]) if len(sys.argv) > 4 else None,
        )
        print(json.dumps(matrix, sort_keys=True, indent=2))
        return
    stock = load(raw / "stock.json.gz")["outcomes"]
    assert all(e["Action"] == "pass" for e in stock)
    events = Counter(e["Package"].split("/")[-1] for e in stock if "Test" in e)
    assert len(events) == 5 and sum(events.values()) == 730
    first = collection(raw / "first", ledger, first=True)
    runs = [
        collection(
            raw / run,
            ledger,
            boundary=raw / "midnight" / run,
            extra=raw / "extra" / run,
        )
        for run in RUNS
    ]
    for other in runs[1:]:
        assert other == runs[0]
    for name, value in first["arms"].items():
        if "partial" not in value:
            assert value == runs[0]["arms"][name], name
    counts = Counter()
    by_family = Counter(c["family"] for rec in ledger for c in rec["dispatches"])
    for record in ledger:
        counts[record["collection"]] += len(record["dispatches"])
    print(
        json.dumps(
            dict(
                ego=PIN,
                binary=BINARY,
                stock_pass=dict(events),
                collections=RUNS,
                archives=len(ledger),
                total_http=sum(counts.values()),
                by_family=dict(by_family),
                http_by_collection=dict(counts),
                first_partial={
                    k: v for k, v in first["arms"].items() if "partial" in v
                },
                common=runs[0],
            ),
            sort_keys=True,
            indent=2,
        )
    )
    if len(sys.argv) == 2:
        with Path(sys.argv[1]).open("xb") as output:
            with gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=0) as out:
                for row in ledger:
                    out.write(pack(row) + b"\n")


if __name__ == "__main__":
    main()
