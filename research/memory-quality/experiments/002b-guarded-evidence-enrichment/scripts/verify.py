"""Replay only published bytes. No cluster, write access or third-party dependencies."""
import base64, datetime, sys, zipfile, math, json, gzip, hashlib, tempfile, statistics, importlib.util, zlib
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
if not __debug__:
    raise RuntimeError("Assertions required")
root = Path(__file__).resolve().parents[1]
raw = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "raw"
old = root.parent / "002-evidence-preservation"
matrix = json.loads((root / "fixtures/matrix.json").read_text())
claims = json.loads((old / "datasets/fixture.json").read_text())["claims"]
expected = json.loads((root / "fixtures/expected.json").read_text())
for line in (root / "fixtures/SHA256SUMS").read_text().splitlines():
    digest, name = line.split()
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest


def module(name):
    spec = importlib.util.spec_from_file_location(
        name, old / "harness" / (name + ".py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


score, verify = module("score"), module("verify")
report = {"freeze": "ddc692eb46a37196608b08a245a632334d0ff192"}


def stable(x):
    """Compare payloads and CR specs separately, excluding only generated times."""
    if isinstance(x, list):
        return [stable(v) for v in x]
    if isinstance(x, dict):
        result = {}
        for k, v in x.items():
            if k in ("createdAt", "updatedAt", "staleAfter"):
                result[k] = bool(v)
            elif k == "bytes":
                decoded = json.loads(base64.b64decode(v))
                decoded.pop("at")
                result[k] = decoded
            elif k == "cascaded" and isinstance(v, list):
                result[k] = sorted(v)
            else:
                result[k] = stable(v)
        return result
    return x


def legacy():
    pairs = defaultdict(dict)
    schemas = {}
    for arm in "ABD":
        counts = defaultdict(Counter)
        totals = Counter()
        with tempfile.TemporaryDirectory() as tmp:
            for archive in sorted(raw.glob(arm + "*.zip")):
                with zipfile.ZipFile(archive) as z:
                    assert z.testzip() is None
                    z.extractall(Path(tmp) / archive.stem)
            failed = []
            for p in sorted(Path(tmp).glob("*/*/manifest.json")):
                meta = json.loads(p.read_bytes())
                assert meta["source_commit"] == (
                    "5a5057e05a40fc668aa3f39f95b26dc6b66476fd"
                    if arm == "B"
                    else "cd5df3b178e24072ab28e3f93d65213ed31087e4"
                )
                if meta["status"] != "COMPLETE":
                    failed.append(p.parent.name)
                    continue
                assert meta["fixture_sha256"] == verify.sha(
                    old / "datasets/fixture.json"
                )
                assert meta["labels_sha256"] == verify.sha(old / "datasets/labels.json")
                headers, barriers, calls, order = verify.load_trace(
                    p.parent, meta, totals
                )
                assert meta["xray_sha256"] == (
                    "482bbca3c992959bfaa87bb28f9ebd5b71902b4d4908da564c438759d624d74e"
                    if arm == "B"
                    else "56ff09f38076992f3e068d127027be050faac96f783275f44919bc5152851bec"
                )
                case = meta["arm"]
                label = verify.LABELS["cases"][case]
                r = score.score(p.parent)
                verify.check_run(
                    label["scenario"],
                    r,
                    label,
                    headers,
                    barriers,
                    calls,
                    order,
                    counts[case],
                )
                counts[case]["runs"] += 1
                if case == "E10":
                    for key in ("distinct_cr_versions", "same_second_writes"):
                        counts[case][key] += r[key]
                if case == "E07":
                    schema = {
                        v["name"]: v
                        for v in next(v for v in headers if isinstance(v, list))
                    }
                    assert schemas.setdefault(arm, schema) == schema
                    assert r["same_snapshot"] and r["both_acknowledged"]
                if arm == "D":
                    trace = p.parent / "cluster-control.jsonl"
                    assert verify.sha(trace) == meta["cluster_control"]["sha256"]
                    o, w, y, lost, z, f, retry, last = map(
                        json.loads, trace.read_text().splitlines()
                    )
                    assert (
                        w["exit_code"] == retry["exit_code"] == 0
                        and lost["exit_code"]
                        and "(Conflict)" in lost["stderr"]
                    )
                    assert y["response"] == z["response"] == f["response"]
                    assert y["response"]["spec"]["evidenceRefs"] == ["e1", "e2"]
                    assert (
                        json.loads(lost["request_body"])["metadata"]["resourceVersion"]
                        == o["response"]["metadata"]["resourceVersion"]
                    )
                    assert last["response"]["spec"]["evidenceRefs"] == [
                        "e1",
                        "e2",
                        "e3",
                    ]
                    continue
                for key in [
                    "revision_snapshots",
                    "native_timestamp_changes",
                    "same_second_writes",
                    "cr_timestamp_collision",
                    "cr_revision_equal",
                    "schema",
                    "tools",
                    "schema_candidates",
                    "guard_candidates",
                ]:
                    r.pop(key, None)
                if case == "E06":
                    blob = json.loads(base64.b64decode(r["refutation"]["bytes"]))
                    blob.pop("at")
                    r["refutation"]["bytes"] = blob
                for step, (_, data, _) in calls.items():
                    r["native/" + step] = stable(data)
                for step, objects in barriers.items():
                    r["cr/" + step] = stable(
                        {key: v["spec"] for key, v in objects.items()}
                    )
                pairs[p.parent.name][arm] = r
            report[arm] = dict(cases=counts, totals=totals, incomplete=failed)
    assert len(pairs) == 65 and all(set(v) == set("AB") for v in pairs.values())
    assert counts["E07"]["runs"] == 10
    removed = schemas["B"].pop("append_memory_evidence")
    schemas["B"]["fetch_memory"]["inputSchema"]["properties"].pop("persisted_revision")
    assert schemas["A"] == schemas["B"] == schemas["D"]
    diffs = {
        k: [
            key
            for key in sorted(set(v["A"]) | set(v["B"]))
            if v["A"].get(key) != v["B"].get(key)
        ]
        for k, v in pairs.items()
    }
    inventories = {}
    for k, keys in diffs.items():
        for key in keys:
            if not key.startswith("cr/"):
                continue
            a, b = [pairs[k][arm][key] for arm in "AB"]
            inventories[k + "/" + key] = dict(
                A_only=sorted(a.keys() - b.keys()),
                B_only=sorted(b.keys() - a.keys()),
                changed=sorted(id for id in a.keys() & b.keys() if a[id] != b[id]),
            )
    report["compatibility"] = {
        "inventories": inventories,
        "native_call_pairs": sum(
            sum(key.startswith("native/") for key in pair["A"])
            for pair in pairs.values()
        ),
        "cr_list_pairs": sum(
            sum(key.startswith("cr/") for key in pair["A"]) for pair in pairs.values()
        ),
        "paired": len(pairs),
        "existing_tools": len(schemas["A"]),
        "deltas": {k: v for k, v in diffs.items() if v},
    }


def records(path):
    with gzip.open(path) as stream:
        yield from map(json.loads, stream)


def get(rows, op):
    return [r for r in rows if r["op"] == op]


def rv(x):
    return x["metadata"]["resourceVersion"]


def token(x):
    return hashlib.sha256((x["metadata"]["uid"] + "\0" + rv(x)).encode()).hexdigest()


def refs(x):
    return x["spec"].get("evidenceRefs", [])


def same(x, item):
    return all(
        x["spec"].get(k) == item.get(k)
        for k in ("content", "status", "id", "evidenceRefs", "title", "supersedes")
    )


def pct(values, p):
    return sorted(values)[math.ceil(len(values) * p / 100) - 1]


def dist(vals):
    return dict(
        n=len(vals),
        maximum=max(vals),
        **{str(p): pct(vals, p) for p in [50, 95, 99] if p < 99 or len(vals) >= 1000}
    )


def waves(rows):
    groups = defaultdict(list)
    for v in rows:
        if v["op"] in ("state", "barrier"):
            groups[v["cr"]["spec"]["id"]].append(v)
        elif "id" in v:
            groups[v["id"]].append(v)
    for name, g in groups.items():
        (gate,) = get(g, "barrier")
        n = gate["writers"]
        retry = gate["retry"]
        initial = gate["cr"]
        assert refs(initial) == ["e1"]
        attempts = get(g, "race")
        first = [v for v in attempts if not v["try"]]
        obs = get(g, "observe")
        assert len(first) == n and len({v["ref"] for v in first}) == n
        assert (
            max(v["at"] for v in obs[:n])
            <= gate["at"]
            <= min(v["start"] for v in first)
        )
        assert all(v["revision"] == token(initial) for v in first)
        assert sum(not v["error"] for v in first) == 1
        assert all(v["error"] in ("", "revision_conflict") for v in attempts)
        for t in attempts:
            prior = [
                v for v in obs if v["client"] == t["client"] and v["at"] <= t["start"]
            ][-1]["items"][0]
            assert (
                prior["revision"] == t["revision"]
                and prior["content"] == claims["c1"]["content"]
                and prior["status"] == "active"
            )
            if t["reply"]:
                assert t["reply"]["evidenceRefs"] == prior["evidenceRefs"] + [t["ref"]]
        final = get(g, "state")[0]["cr"]
        won = [t for t in attempts if not t["error"]]
        assert len(won) == (n if retry else 1)
        assert (
            refs(final) == ["e1"] + [t["ref"] for t in won]
            and token(final) == won[-1]["reply"]["revision"]
        )
        assert final["spec"]["content"] == initial["spec"]["content"]
        mirrors = get(g, "mirror")[-(2 if name == "pair" else 1) :]
        assert all(v["items"] and same(final, v["items"][0]) for v in mirrors)
        yield dict(
            n=n,
            retry=retry,
            attempts=len(attempts),
            won=len(won),
            conflicts=len(attempts) - len(won),
            us=[v["us"] for v in attempts],
            mirror_us=max(v["us"] for v in mirrors),
            elapsed_us=(mirrors[-1]["at"] - gate["at"]) // 1000,
        )


def concurrency():
    groups = defaultdict(list)
    for path in sorted((raw / "waves").glob("*.gz")):
        for w in waves(records(path)):
            groups[(w["n"], w["retry"])].append(w)
    assert len(groups) == 10
    report["waves"] = []
    for (n, retry), group in sorted(groups.items()):
        assert len(group) == matrix["rounds"]
        report["waves"].append(
            dict(
                n=n,
                retry=retry,
                rounds=len(group),
                **{
                    k: sum(v[k] for v in group)
                    for k in ["attempts", "won", "conflicts"]
                },
                request_us=dist([t for w in group for t in w["us"]]),
                elapsed_us=dist([w["elapsed_us"] for w in group]),
                mirror_us=dist([w["mirror_us"] for w in group])
            )
        )


def cases(batch):
    counts = Counter()
    for p in sorted((raw / batch).glob("*.gz")):
        if json.loads(p.with_suffix("").with_suffix(".json").read_text())["exit"]:
            continue
        rows = list(records(p))
        assert get(rows, "done")
        case = rows[0]["case"]
        counts[case] += 1
        s = [v["cr"] for v in get(rows, "state")]
        a = get(rows, "append")
        errors = [v["error"] for v in a]
        f = get(rows, "fetch")
        conflict = "revision_conflict"
        if case not in ["S11", "S12"]:
            assert token(s[0]) == f[0]["items"][0]["revision"]
        if case == "S02":
            assert errors == ["", conflict, ""] and f[1]["items"][0][
                "revision"
            ] == token(s[0])
            assert (
                s[1] == s[2]
                and [refs(s[1]), refs(s[3])] == expected["safety"][case][1:]
            )
            assert token(s[1]) == a[2]["revision"] and same(s[1], f[-1]["items"][0])
        elif case == "S04":
            assert (
                errors == [conflict]
                and s[1]["spec"] == s[2]["spec"]
                and refs(s[2]) == ["ec"]
            )
            assert (
                s[2]["spec"]["content"] == claims["corrected"]["content"]
                and not get(rows, "reconsider")[0]["applicable"]
            )
        elif case in ["S05", "S06"]:
            if case == "S05":
                new = s.pop(2)
                assert (
                    new["spec"]["supersedes"] == ["c1"]
                    and refs(new) == ["ec"]
                    and new["spec"]["content"] == claims["corrected"]["content"]
                )
            for j in range(1 if case == "S05" else 2):
                assert errors[2 * j] == conflict and "not active" in errors[2 * j + 1]
                x, y, z = s[4 * j + 1 : 4 * j + 4]
                assert (
                    x["spec"]["status"] == ("superseded" if case == "S05" else "stale")
                    and x["spec"] == y["spec"] == z["spec"]
                )
        elif case == "S07":
            assert all(errors[:3]) and errors[3:] == ["", "", "", conflict, ""]
            assert s[0] == s[1] == s[2] == s[3] == s[4] and s[5] == s[6] == s[7]
            assert refs(s[5]) == ["e1", "e2"] and refs(s[-1]) == ["e1", "e2", "e3"]
        elif case == "S08":
            assert (
                s[0]["metadata"]["uid"] != s[1]["metadata"]["uid"]
                and errors[0] == conflict
            )
            assert all("not found" in v for v in errors[1:])
            assert all(
                set(v["ids"]).isdisjoint(["missing", "c1a"])
                for v in get(rows, "inventory")
            )
            assert all(v["spec"] == s[1]["spec"] for v in s[2:])
        elif case == "S09":
            assert (
                refs(s[-1]) == ["e1", "e2"]
                and len(errors) == 7
                and all("not found" in v for v in errors[1:])
            )
            assert all(not v["items"] for v in f[1:])
            for x, y in zip(get(rows, "before"), get(rows, "after"), strict=True):
                assert x["cr"]["spec"] == y["cr"]["spec"]
        elif case == "S10":
            assert (
                len(get(rows, "start")) == 2
                and errors == ["", conflict]
                and refs(s[1]) == ["e1", "e2"]
            )
            assert (
                token(s[1])
                == a[0]["reply"]["revision"]
                == f[1]["items"][0]["revision"]
                == token(s[2])
            )
            assert same(s[1], get(rows, "mirror")[1]["items"][0])
        elif case == "S11":
            assert len(get(rows, "start")) == 2 and len(list(waves(rows))) == 1
        elif case == "S12":
            counts["stale_index"] += errors[:8:2].count(conflict)
            assert all(not v for v in errors[1:8:2])
            assert refs(s[-1]) == [
                "e1",
                "index0",
                "index1",
                "index2",
                "index3",
                "parallel",
            ]
            for x, y in zip(get(rows, "before"), get(rows, "indexed"), strict=True):
                assert (
                    y["cr"]["spec"]["embedding"]
                    and x["cr"]["spec"]["content"] == y["cr"]["spec"]["content"]
                )
                counts["rv_changes"] += rv(x["cr"]) != rv(y["cr"])
        elif case == "S13":
            assert get(rows, "held")[0]["at"] < a[0]["start"] and refs(
                get(rows, "committed")[0]["cr"]
            ) == ["e1", "e2"]
            assert any(v["code"] == 409 for v in get(rows, "api")) and refs(s[1]) == [
                "e1",
                "e2",
            ]
            counts["divergent"] += not same(s[1], get(rows, "mirror")[1]["items"][0])
            assert (
                "e2" not in refs(s[2])
                and "e2" in refs(s[3])
                and s[4]["spec"]["status"] == "stale"
            )
        elif case == "S14":
            assert len(errors) == 5 and all(errors)
            assert all(refs(v) == ["e1"] for v in s[:-1]) and refs(s[-1]) == [
                "e1",
                "lost",
            ]
            assert all(
                same(x, t["items"][0]) for x, t in zip(s[1:], f[2::2], strict=True)
            )
        elif case == "S16":
            assert refs(s[1]) == ["e1", "e2", "missing", "ew"] and refs(s[-1]) == [
                "ec",
                "e1",
            ]
        else:
            raise ValueError(case)
    report[batch] = counts


def boundary():
    counts = Counter()
    for file in sorted((raw / "boundary").glob("*.jsonl")):
        rows = list(map(json.loads, file.read_bytes().splitlines()))
        r = {v["op"]: v for v in rows}
        assert len(r) == 11
        first = r["A.fetch"]
        for role in ("reader", "member"):
            read, write = r[role + ".fetch"], r[role + ".append"]
            assert [x["id"] for x in read["reply"]] == [
                "c1"
            ] and "insufficient_scope" in write["error"]
            assert write["cr"] == first["cr"] and not write["reply"]
            counts[role + "_denied"] += 1
        queued, append, after = [
            r[k] for k in ["B.legacy", "A.append", "A.afterRelease"]
        ]
        assert queued["end"] < append["start"] < append["end"] < after["start"]
        assert not queued["error"] and not append["error"]
        assert refs(queued["cr"]) == ["e1"] and refs(append["cr"]) == ["e1", "e2"]
        assert token(append["cr"]) == append["reply"]["revision"]
        assert same(after["cr"], after["reply"][0])
        counts["lost_after_release"] += refs(after["cr"]) == ["e1", "e3"]
        d = r["A.timedAppend"]
        deadline = (
            datetime.datetime.fromisoformat(d["cr"]["spec"]["staleAfter"]).timestamp()
            * 1e9
        )
        assert d["start"] < deadline < d["end"]
        counts["crossed_deadline"] += not d["error"] and refs(d["cr"]) == ["e1", "e2"]
        counts["runs"] += 1
    assert counts["runs"] == 10
    report["boundary"] = counts


def benchmark():
    result = []
    for path in sorted((raw / "serial").glob("*.gz")):
        samples = []
        api = Counter()
        reset = 0
        for r in records(path):
            if r["op"] == "sample":
                before = r["cr"]
                size, mode = r["size"], r["mode"]
                assert len(refs(before)) == size
                want = refs(before) + [r["ref"]]
                idx = r["index"]
            if r["op"] == "reset409":
                reset += 1
            if r["op"] == "api":
                api["status" if r["path"].endswith("/status") else r["method"]] += 1
            if r["op"] == "mirror":
                mirror = r
            if r["op"] == "measurement":
                assert idx == r["index"] and refs(r["cr"]) == want and not r["error"]
                assert (
                    before["spec"]["content"]
                    == r["cr"]["spec"]["content"]
                    == claims["c1"]["content"]
                )
                if mode != "legacy":
                    assert token(before) == r["revision"] and same(r["cr"], r["reply"])
                if mode == "retry":
                    assert (
                        r["stale"] != r["revision"]
                        and r["conflict"] == "revision_conflict"
                    )
                assert rv(before) != rv(r["cr"])
                assert r["ack_us"] <= r["readback_us"] <= r["total_us"]
                assert same(r["cr"], mirror["items"][0])
                samples.append(
                    {
                        k: r[k]
                        for k in [
                            "index",
                            "ack_us",
                            "readback_us",
                            "workflow_us",
                            "total_us",
                            "reject_us",
                        ]
                    }
                )
            if r["op"] == "stop":
                cpu = r["cpu_us"]
        assert [v["index"] for v in samples] == list(
            range(-5, matrix["samples_per_size_path"])
        )
        measured = samples[5:]
        result.append(
            dict(
                mode=mode,
                size=size,
                samples=len(measured),
                warmup=5,
                reset409=reset,
                api=api,
                cpu_us=cpu,
                **{
                    key: dist([v[key] for v in measured])
                    for key in [
                        "ack_us",
                        "readback_us",
                        "workflow_us",
                        "total_us",
                        "reject_us",
                    ]
                },
                per_second=round(
                    1e6 / statistics.mean(v["workflow_us"] for v in measured), 2
                )
            )
        )
    assert len(result) == 12
    report["benchmark"] = result


def inventory():
    summary = {}
    for batch in [
        "initial",
        "scaling",
        "waves",
        "recovery",
        "indexing",
        "costs",
        "benchmark",
        "serial",
    ]:
        c = Counter()
        for file in sorted((raw / batch).glob("*.json")):
            meta = json.loads(file.read_bytes())
            trace = file.with_suffix(".jsonl.gz")
            if batch == "benchmark" and file.stem == "S17-1-100-legacy-1000":
                try:
                    gzip.decompress(trace.read_bytes())
                except gzip.BadGzipFile:
                    c["invalid_crc"] += 1
                else:
                    raise ValueError("Original integrity failure missing")
                continue
            if batch == "scaling":
                data = zlib.decompressobj(31).decompress(trace.read_bytes())
                rows = [json.loads(line) for line in data.split(b"\n")[:-1]]
            else:
                rows = records(trace)
            ops = Counter(r["op"] for r in rows)
            if meta["exit"]:
                c["incomplete"] += 1
                c["partial_measurements_including_warmup"] += ops["measurement"]
                c["partial_round_states"] += ops["state"]
            else:
                assert ops["done"] == 1
                c["completed"] += 1
        summary[batch] = c
    report["attempts"] = summary


if __name__ == "__main__":
    legacy()
    concurrency()
    for batch in ["initial", "recovery", "indexing"]:
        cases(batch)
    boundary()
    benchmark()
    inventory()
    print(json.dumps(report, indent=2, sort_keys=True))
