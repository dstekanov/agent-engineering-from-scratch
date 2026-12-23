"""Reconstruct the reporting service observations from SDK replies, CRs and PUT receipts."""
import sys

sys.dont_write_bytecode = True
from collections import defaultdict, Counter
import hashlib, json
from verify import get, records, root, refs, rv, same, token, pct

assert __debug__
fixture = root / "fixtures/reporting.json"
assert (
    hashlib.sha256(fixture.read_bytes()).hexdigest()
    == fixture.with_suffix(".sha256").read_text().split()[0]
)
f = json.loads(fixture.read_text())
daily, old, corrected = [f["claims"][k]["content"] for k in ["c1", "old", "corrected"]]
out = {
    "freeze": "c34675bc6613c66f6b3bdd0af07d950d5abb6677",
    "incomplete": [],
    "cases": defaultdict(Counter),
    "waves": [],
}
timings = defaultdict(list)
groups = defaultdict(list)
seen = set()
uids = set()


def dist(v):
    if not v:
        return None
    return dict(
        n=len(v),
        median=pct(v, 50),
        p95=pct(v, 95) if len(v) >= 20 else None,
        maximum=max(v),
    )


def audit(rows, arm):
    points = get(rows, "point")
    seed = points[0]["cr"]
    assert refs(seed) == f["initial"] and seed["spec"]["status"] == "active"
    uid = seed["metadata"]["uid"]
    assert uid not in uids
    uids.add(uid)
    for p in points:
        if p["id"] == seed["spec"]["id"]:
            assert p["cr"]["metadata"]["uid"] == uid
        m = next(
            r
            for r in rows
            if r["op"] == "mirror" and r["at"] >= p["at"] and r["id"] == p["id"]
        )
        p["agrees"] = bool(m["items"] and same(p["cr"], m["items"][0]))
        if arm == "C":
            r = next(
                r
                for r in rows
                if r["op"] == "read" and r["at"] >= p["at"] and r["client"] == -1
            )
            assert (
                same(p["cr"], r["items"][0])
                and token(p["cr"]) == r["items"][0]["revision"]
            )
    for r in get(rows, "read"):
        assert (
            not r["error"] and len(r["items"]) == 1 and r["items"][0]["id"] == r["id"]
        )
        if r["client"] >= 0:
            timings[arm + " read"].append(r["us"])
    for r in get(rows, "send"):
        assert r["error"] in ("", "revision_conflict")
        assert bool(r["reply"]) != bool(r["error"])
        prior = [
            x
            for x in get(rows, "read")
            if x["client"] == r["client"] and x["at"] <= r["start"]
        ][-1]
        it = prior["items"][0]
        assert it["id"] == r["id"] and r["revision"] == it.get("revision", "")
        want = list(dict.fromkeys(it["evidenceRefs"] + r["add"]))
        if r["try"]:
            assert (
                it["content"] == daily
                and it["status"] == "active"
                and it["subject"] == seed["spec"]["subject"]
            )
            assert any(
                x["applicable"] and prior["at"] <= x["at"] <= r["start"]
                for x in get(rows, "evaluate")
            )
        if arm == "C":
            if r["reply"]:
                assert (
                    r["reply"]["evidenceRefs"] == want
                    and it["content"] == r["reply"]["content"]
                )
                assert any(
                    token(x["cr"]) == r["reply"]["revision"]
                    and same(x["cr"], r["reply"])
                    for x in points + get(rows, "storage")
                    if "cr" in x
                )
        else:
            assert (
                r["request"]["EvidenceRefs"] == want
                and r["request"]["Content"] == it["content"]
            )
            assert r["reply"]["status"] == "updated" and r["reply"]["id"] == it["id"]
        timings[arm + " write"].append(r["us"])
        timings[arm + (" retry" if r["try"] else " first")].append(r["us"])
    return points


def ordinary(rows, case, arm):
    points = audit(rows, arm)
    p = {v["step"]: v["cr"] for v in points}
    s = get(rows, "send")
    t = out["cases"][case + arm]
    t.update(
        runs=1,
        attempts=len(s),
        acks=sum(not r["error"] for r in s),
        conflicts=sum(r["error"] == "revision_conflict" for r in s),
        retries=sum(r["try"] > 0 for r in s),
        mirror_mismatch=sum(not x["agrees"] for x in points),
        checkpoints=len(points),
        final_mismatch=int(not points[-1]["agrees"]),
        **{"mismatch_" + x["step"]: int(not x["agrees"]) for x in points},
    )
    end = points[-1]["cr"]
    final = refs(end)
    t["duplicates"] += len(final) - len(set(final))
    assert p["seed"]["spec"]["content"] == (old if case in ["S04", "S05"] else daily)
    if case in ["S01", "S02"]:
        reads = [r for r in get(rows, "read") if r["client"] >= 0]
        assert [r["client"] for r in reads[:2]] == [0, 1] and refs(p["A"]) == [
            "E1",
            "E2",
        ]
        assert reads[1]["items"][0]["evidenceRefs"] == (
            ["E1"] if case == "S02" else ["E1", "E2"]
        )
        assert (reads[1]["at"] < s[0]["start"]) == (case == "S02")
        assert points[1]["at"] < s[1]["start"]
        if case == "S02" and arm == "C":
            assert reads[0]["items"] == reads[1]["items"] and p["A"] == p["B"]
            assert (
                s[1]["error"] == "revision_conflict" and reads[2]["start"] > s[1]["at"]
            )
        t.update(
            expected=3,
            kept=len(set(f["sequential"]) & set(final)),
            confirmed_lost=int("E2" not in final),
            ordered=int(final == f["sequential"]),
            claim_changes=int(end["spec"]["content"] != daily),
        )
        if case == "S02":
            t["stale_detected"] += int(s[1]["error"] == "revision_conflict")
    elif case in ["S04", "S05"]:
        changed = p["changed"]
        assert next(v for v in points if v["step"] == "changed")["at"] < s[0]["start"]
        assert s[0]["add"] == ["E3"] and len(s) == 1
        if arm == "C":
            assert not get(rows, "evaluate")[0]["applicable"]
        if case == "S04":
            assert changed["spec"]["content"] == corrected and refs(changed) == ["E2"]
            t.update(
                rollback=int(end["spec"]["content"] == old),
                corrected=int(end["spec"]["content"] == corrected),
                correct_ref=int("E2" in final),
                obsolete=int("E3" in final),
            )
        else:
            assert p["replacement"]["spec"] == p["successor"]["spec"]
            assert changed["spec"]["status"] == "superseded"
            t.update(
                retired=int(p["stale"]["spec"]["status"] == "superseded"),
                edited=int(refs(p["stale"]) != refs(changed)),
                successor=int(
                    end["spec"]["supersedes"] == ["c1"]
                    and final == ["E2"]
                    and end["spec"]["content"] == corrected
                    and end["spec"]["status"] == "active"
                ),
            )
    elif case == "S06":
        assert [r["add"] for r in s] == f["idempotency"]
        pairs = list(zip(points, points[1:]))
        t.update(
            ordered=int(final == f["ordered_union"]),
            unique=len(set(final)),
            mutations=sum(x["cr"]["spec"] != y["cr"]["spec"] for x, y in pairs),
            rv_changes=sum(rv(x["cr"]) != rv(y["cr"]) for x, y in pairs),
            puts=sum(v["code"] == 200 for v in get(rows, "storage")),
            claim_changes=sum(x["cr"]["spec"]["content"] != daily for x in points),
        )
        for j, (x, y) in enumerate(pairs):
            t["step_" + str(j) + "_rv_changes"] += rv(x["cr"]) != rv(y["cr"])
            t["order_errors"] += refs(y["cr"]) != list(
                dict.fromkeys(refs(x["cr"]) + s[j]["add"])
            )
    elif case == "S08":
        assert len(get(rows, "start")) == 2 and len(get(rows, "shutdown")) == 1
        t.update(
            clean_exit=int(get(rows, "shutdown")[0]["exit"] == 0),
            unchanged=int(p["before"] == p["restart"]),
            revision_equal=int(token(p["before"]) == token(end)),
            preserved=int(
                final == ["E1", "E2"]
                and end["spec"]["content"] == daily
                and end["spec"]["status"] == "active"
            ),
        )
    else:
        raise ValueError(case)


def wave(rows, arm):
    start = rows[0]
    n, retry = start["writers"], start["retry"]
    points = audit(rows, arm)
    (gate,) = get(rows, "gate")
    initial = gate["cr"]
    assert (
        token(initial) == token(points[0]["cr"])
        and initial["spec"] == points[0]["cr"]["spec"]
        and initial["spec"]["content"] == daily
    )
    r = get(rows, "read")
    before = [x for x in r if x["client"] >= 0 and x["at"] < gate["at"]]
    assert sorted(x["client"] for x in before) == list(range(n))
    assert all(same(initial, x["items"][0]) for x in before)
    s = get(rows, "send")
    first = s[:n]
    want = {"W" + str(i) for i in range(n)}
    assert {x["add"][0] for x in first} == want and all(
        x["start"] >= gate["at"]
        and x["try"] == 0
        and x["add"] == ["W" + str(x["client"])]
        for x in first
    )
    assert all(0 < x["try"] <= f["max_retries"] for x in s[n:]) and (
        retry or len(s) == n
    )
    assert all(x["revision"] == token(initial) for x in first) if arm == "C" else True
    acks = {x["add"][0] for x in s if not x["error"]}
    conflicts = sum(x["error"] == "revision_conflict" for x in first)
    first_set = set(refs(points[1]["cr"]))
    final = refs(points[-1]["cr"])
    kept = set(final)
    storage = get(rows, "storage")
    persisted = set().union(*(refs(x["cr"]) for x in storage + points if "cr" in x))
    assert kept <= want | {"E1"}
    failed = want - first_set
    retried = {x["add"][0] for x in s[n:]}
    win = [x for x in first if x["reply"]]
    if arm == "C":
        assert (
            len(win) == 1
            and conflicts == n - 1
            and first_set == {"E1", win[0]["add"][0]}
        )
        assert not retry or retried == failed
    t = dict(
        rounds=1,
        requested=n,
        attempts=len(s),
        acks=sum(not x["error"] for x in s),
        first_acks=len(win),
        first_conflicts=conflicts,
        conflicts=sum(bool(x["error"]) for x in s),
        retries=len(s) - n,
        first_kept=len(first_set & want),
        need=len(failed) if retry else 0,
        retried=len(retried),
        converged=len(retried & failed & kept),
        recovered=len(failed & kept),
        expected=n + 1,
        kept=len(kept),
        missing=len(want - kept),
        ack_missing=len(acks - kept),
        confirmed_lost=len((acks & persisted) - kept),
        confirmed=len(acks & persisted),
        duplicates=len(final) - len(kept),
        claim_changes=int(points[-1]["cr"]["spec"]["content"] != daily),
        put409=sum(x["code"] == 409 for x in storage),
        put200=sum(x["code"] == 200 for x in storage),
        mirror_mismatch=int(not points[-1]["agrees"]),
        first_mismatch=int(not points[1]["agrees"]),
        complete=int(kept == want | {"E1"}),
    )
    elapsed = (rows[-1]["at"] - gate["at"]) // 1000
    recovery = (
        (
            rows[-1]["at"]
            - next(
                x["start"]
                for x in r
                if x["client"] >= 0 and x["start"] > points[1]["at"]
            )
        )
        // 1000
        if retry
        else 0
    )
    groups[arm, n, retry].append((t, elapsed, recovery, [x["us"] for x in s]))


for file in sorted((root / "raw").glob("reporting*/*.json")):
    meta = json.loads(file.read_bytes())
    if meta["exit"]:
        out["incomplete"].append(str(file.relative_to(root)))
        continue
    rows = list(records(file.with_suffix(".jsonl.gz")))
    case, rep, arm = file.stem.split("-")
    assert all(x["case"] == case and x["run"] == meta["run"] == file.stem for x in rows)
    assert get(rows, "arm")[0]["arm"] == arm and len(get(rows, "done")) == 1
    assert file.stem not in seen
    seen.add(file.stem)
    if case != "S03":
        ordinary(rows, case, arm)
    else:
        idx = [i for i, v in enumerate(rows) if v["op"] == "begin"]
        ends = [i for i, v in enumerate(rows) if v["op"] == "end"]
        for i, j in zip(idx, ends, strict=True):
            wave(rows[i : j + 1], arm)
assert seen == {
    f"{case}-{i+1}-{arm}"
    for case, n in f["stores"].items()
    for i in range(n)
    for arm in ("C" if case == "S08" else "ABC")
}
assert len(groups) == 24
for (arm, n, retry), vals in sorted(groups.items()):
    assert len(vals) == f["rounds"]
    c = Counter()
    for t, *_ in vals:
        c.update(t)
    out["waves"].append(
        dict(
            arm=arm,
            n=n,
            retry=retry,
            **c,
            elapsed_us=dist([v[1] for v in vals]),
            recovery_us=dist([v[2] for v in vals]) if retry else None,
            write_us=dist([u for v in vals for u in v[3]]),
        )
    )
out["latency_us"] = {k: dist(v) for k, v in timings.items()}
out.update(stores=len(seen), targets=len(uids))
print(json.dumps(out, sort_keys=True, indent=2))
