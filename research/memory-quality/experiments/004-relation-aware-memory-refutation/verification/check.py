"""Independent reconstruction from HTTP bodies, Go snapshots and persisted specs.
Run from the experiment root with Python 3.11, assertions enabled. No scorer imports.
"""

import base64, collections, gzip, hashlib, json, statistics
from pathlib import Path

if not __debug__:
    raise RuntimeError("enable assertions")


def read(name):
    return json.loads(Path(name).read_text())


def verify(name):
    entries = Path(name).read_text().splitlines()
    for line in entries:
        checksum, file = line.split("  ", 1)
        assert hashlib.sha256(Path(file).read_bytes()).hexdigest() == checksum, file
    return len(entries)


counts = {f: verify(f + ".sha256") for f in ("protocol", "raw", "results")}
graphs = read("fixtures/graphs.json")
oracle = read("fixtures/oracle.json")
design = read("fixtures/design.json")
answers = read("results/decisions.json")
metrics = read("results/metrics.json")
assert len(graphs) == len(oracle) == len(answers) == 265
assert len({(v["domain"], v["facts"]) for v in design.values()}) == 120
K, T, U = "KEEP_ACTIVE", "RETIRE", "REQUIRES_REEVALUATION"
labels = [K, T, U]


def reconstruct(before, root):
    # Alternative derivation check along paths to terminal observations.
    def survives(x, path):
        if x == root or x in path:
            return False
        if x not in before:
            return True
        parents = before[x].get("evidenceRefs", [])
        return not parents or any(survives(p, path + [x]) for p in parents)

    def review(x):
        if x not in before or x == root:
            return False
        row = before[x]
        if row["origin"] != "derived" or not survives(x, []):
            return False
        if any(l["toId"] == x for l in before[root].get("links", [])):
            return True
        if any(l["toId"] == root for l in row.get("links", [])):
            return True
        return any(
            not survives(p, []) or review(p) for p in row.get("evidenceRefs", [])
        )

    for x, row in before.items():
        if row["status"] != "active" or x == root:
            continue
        derived = row["origin"] == "derived"
        direct = root in row.get("evidenceRefs", [])
        typed = {l["relation"] for l in row.get("links", []) if l["toId"] == root}
        fail = derived and not survives(x, [])
        yield (
            x,
            {
                "go": T if derived and (direct or typed) else K,
                "B": T if derived and direct else K,
                "C": T
                if derived
                and (
                    direct or typed.intersection(["explains", "caused_by", "triggers"])
                )
                else K,
                "D": T if fail else K,
                "E": T if fail else U if review(x) else K,
            },
        )


def records(layer, n):
    with gzip.open(f"raw/{layer}-{n}.jsonl.gz") as f:
        lines = [json.loads(l) for l in f]
    assert "start" in lines[0] and "end" in lines[-1]
    return lines


def nest(a):
    return {v["id"]: v for v in a.values()}


def status(a):
    return {i: v["status"] for i, v in a.items()}


def body(m):
    return json.loads(json.loads(m["response"])["result"]["content"][0]["text"])


def items(r):
    return [i["id"] for i in r.get("items") or []]


def validate_audit(cell):
    data = json.loads(base64.b64decode(cell["data"]["refuted"]["bytes"]))
    assert data["reason"] == "Audit withdrew report" and data["evidence"] == [
        "event:audit"
    ]


def blank():
    return [[0] * 3 for i in range(3)]


posts = 0
toolcalls = collections.Counter()
paired = again = 0
latency = {"native": [], "go": []}
deltas = collections.Counter()
signatures = {}
for n in (1, 2, 3):
    go = {(v["case"], v["phase"]): v for v in records("go", n) if "store" in v}
    assert len(go) == 535
    cr = {}
    wire = {}
    times = {}
    for r in records("native", n):
        g, p = r["case"], r["phase"]
        if "cr" in r:
            cr[g, p] = nest(r["cr"])
        if "ns" in r:
            times[g, p] = r["ns"]
        if "http" not in r:
            continue
        posts += 1
        assert r["http"] in (200, 202)
        req = json.loads(r["request"])
        if req["method"] != "tools/call":
            continue
        name = req["params"]["name"]
        args = req["params"]["arguments"]
        toolcalls[name] += 1
        payload = body(r)
        assert "error" not in payload
        if name == "get_memory_context":
            assert args["max_depth"] == 8
            name = args["anchor"]
        if name == "search_memory":
            assert args == dict(
                limit=10, query=graphs[int(g[1:]) - 1]["query"], subject=g
            )
        wire[g, p, name] = payload
    assert len(cr) == 535
    matrices = collections.defaultdict(blank)
    families = collections.defaultdict(blank)
    used = set()
    direct = collections.defaultdict(collections.Counter)
    recalls = collections.Counter()
    access = collections.Counter()
    search = collections.Counter()
    for graph in graphs:
        gid = graph["id"]
        root = gid + "-a"
        d = design[gid]
        family = (d["domain"], d["facts"])

        def full(x):
            return x if ":" in x else gid + "-" + x

        def fetched(phase):
            return {v["id"]: v for v in wire[gid, phase, "fetch_memory"]["items"]}

        before = fetched("before")
        after = fetched("after")
        assert set(before) == set(after) == set(map(full, graph["cells"]))
        for local, v in graph["cells"].items():
            key = full(local)
            origin = v["origin"]
            link = [
                (
                    full(l["toId"]),
                    l["relation"],
                    l["weight"],
                    list(map(full, l["evidenceRefs"])),
                )
                for l in v["links"]
            ]
            for p, a in [("before", before), ("after", after)]:
                for layer in [a, cr[gid, p], nest(go[gid, p]["store"])]:
                    cell = layer[key]
                    assert cell["origin"] == origin and cell["content"] == v["content"]
                    assert cell.get("evidenceRefs", []) == list(
                        map(full, v["evidenceRefs"])
                    )
                    assert [
                        (
                            l["toId"],
                            l["relation"],
                            l["weight"],
                            l.get("evidenceRefs", []),
                        )
                        for l in cell.get("links", [])
                    ] == link
            assert before[key]["status"] == {"y": "stale", "z": "superseded"}.get(
                local, "active"
            )
        for p in ["before", "after"] + (["again"] if graph["repeat"] else []):
            a = fetched(p)
            assert status(a) == status(nest(go[gid, p]["store"])) == status(cr[gid, p])
            if p == "before":
                continue
            ack = wire[gid, p, "refute_memory"]
            assert ack["id"] == root and ack["status"] == a[root]["status"] == "stale"
            for cell in [go[gid, p]["store"]["a"], cr[gid, p][root]]:
                validate_audit(cell)
            changed = (
                sorted(
                    i
                    for i in before
                    if i != root and before[i]["status"] != after[i]["status"]
                )
                if p == "after"
                else []
            )
            assert ack["cascaded"] == (go[gid, p]["cascaded"] or []) == changed
            if p == "again":
                assert status(a) == status(after)
                again += 1
            else:
                paired += 1
                latency["go"].append(go[gid, p]["ns"])
                latency["native"].append(times[gid, p])
        for x, pred in reconstruct(before, root):
            key = x[-1]
            truth = oracle[gid][key]
            actual = K if after[x]["status"] == "active" else T
            assert actual == pred["go"]
            pred.update(native=actual, cr=actual)
            for policy, label in pred.items():
                assert answers[gid][policy][key] == label
                if truth["role"] not in ["claim", "successor"]:
                    continue
                y = labels.index(truth["expected"])
                j = labels.index(label)
                matrices[policy][y][j] += 1
                if family not in used:
                    families[policy][y][j] += 1
                if n == 1 and y == 1 and actual == T and j == 0:
                    deltas[policy] += 1
        used.add(family)
        b = before[full("b")]
        if root not in b.get("evidenceRefs", []):
            for link in b.get("links", []):
                if link["toId"] == root:
                    direct[link["relation"]][
                        T if after[full("b")]["status"] == "stale" else K
                    ] += 1
        for p in ["before", "after"]:
            ranked = items(wire[gid, p, "search_memory"])
            contexts = [wire[gid, p, full(q)] for q in "ab"]
            signature = (ranked, [items(v) for v in contexts])
            assert signatures.setdefault((gid, p), signature) == signature
            if d["scenario"] == "S14" and p == "before":
                score = next(
                    i["score"] for i in contexts[1]["items"] if i["id"] == root
                )
                assert abs(score - 0.6 * d["weight"]) < 1e-6
            target = {"S03": "b", "S16": "u"}.get(d["scenario"])
            if target:
                for cutoff in [3, 5, 10]:
                    recalls[p, cutoff] += full(target) in ranked[:cutoff]
            sources = {
                full(v["independent"])
                for v in oracle[gid].values()
                if v["role"] in ("claim", "successor")
                and v["independent"] in graph["cells"]
            }
            access[p] += len(sources & set(fetched(p)))
            for x, v in oracle[gid].items():
                if v["role"] in ("claim", "successor"):
                    search[p, v["expected"]] += full(x) in ranked
    for key, data in [("all", matrices), ("first_per_family", families)]:
        for policy, mat in data.items():
            scores = metrics[key]["layers"][policy]
            assert scores["matrix"] == mat
            assert scores["preservation"] == [mat[0][0], sum(mat[0])]
            assert scores["invalid_retention"] == [mat[1][0], sum(mat[1])]
            assert scores["workload"] == [sum(v[2] for v in mat), sum(map(sum, mat))]
    assert direct == read("results/incoming_only.json")
    for p in ["before", "after"]:
        scores = metrics["all"]["retrieval"][p]
        assert scores["evidence_fetch"] == [access[p], 205]
        for cutoff in [3, 5, 10]:
            assert scores["correction" + str(cutoff)] == [recalls[p, cutoff], 10]
        for label in labels:
            assert scores[label + "_search"][0] == search[p, label]
assert paired == 795 and again == 15
for layer, t in latency.items():
    assert (
        statistics.median(t)
        == metrics["all"]["observations"]["latency"][layer]["median_ns"]
    )
print(
    json.dumps(
        dict(
            verified=counts,
            primary_pairs=paired,
            additional_cycle_pairs=again,
            posts=posts,
            tool_calls=toolcalls,
            reset_invariant_rank_and_context_ids=len(signatures),
            new_invalid_exposures=deltas,
            matrices=matrices,
            first_per_family=families,
            correction_at_3=[recalls["before", 3], recalls["after", 3]],
            evidence_access=access,
        ),
        indent=2,
        sort_keys=True,
    )
)
