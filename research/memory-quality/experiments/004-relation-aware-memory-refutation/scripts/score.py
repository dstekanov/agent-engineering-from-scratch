"""Score every graph and materialize marginal counts. Standard library only."""

import gzip, json, sys, statistics, math
from pathlib import Path
from collections import defaultdict, Counter

sys.path.insert(0, str(Path("policies").resolve()))
from decide import decide, K, T, U


def save(name, data):
    Path("results/" + name + ".json").write_text(
        json.dumps(data, indent=1, sort_keys=True) + "\n"
    )


def load(name):
    return json.loads(Path("fixtures/" + name + ".json").read_text())


graphs = {g["id"]: g for g in load("graphs")}
obs = defaultdict(dict)
for layer in ["go", "native"]:
    for r in [1, 2, 3]:
        for line in gzip.open(f"raw/{layer}-{r}.jsonl.gz"):
            v = json.loads(line)
            if "request" not in v:
                obs[layer, r, v["case"], v["phase"]].update(v)


def byid(items):
    return {i["id"].split("-")[1]: i for i in (items or [])}


def reach(cells, start, edges):
    pool = {start}
    while True:
        new = {y for x in pool for y in edges(cells[x]) if y in cells}
        if new <= pool:
            return pool
        pool |= new


def citations(c):
    return c["evidenceRefs"]


def links(c):
    return [l["toId"] for l in c["links"]]


def statuses(items):
    return {x: v["status"] for x, v in items.items()}


out = {}
runtime = {}
for gid, g in graphs.items():
    cells = g["cells"]
    state = statuses(obs["go", 1, gid, "before"]["store"])
    clean = {
        x: {
            **{k: c[k] for k in ["links", "evidenceRefs", "origin"]},
            "status": state[x],
        }
        for x, c in cells.items()
    }
    out[gid] = {p: decide(p, clean, "a") for p in "BCDE"}
    summaries = []
    for r in [1, 2, 3]:
        go = obs["go", r, gid, "after"]
        na = obs["native", r, gid, "after"]
        expected = {
            x: (
                "stale"
                if x == "a"
                or (
                    state[x] == "active"
                    and v["origin"] == "derived"
                    and "a" in citations(v) + links(v)
                )
                else state[x]
            )
            for x, v in cells.items()
        }
        states = {
            "go": statuses(go["store"]),
            "native": statuses(byid(na["fetch"])),
            "cr": statuses(na["cr"]),
        }
        if r == 1:
            for layer, s in states.items():
                out[gid][layer] = {
                    x: K if s[x] == "active" else T
                    for x in cells
                    if x != "a" and state[x] == "active"
                }
        summaries.append(
            dict(
                reset=r,
                agree=len({tuple(sorted(s.items())) for s in states.values()}) == 1
                and (go["cascaded"] or []) == na["refute"]["cascaded"],
                contract={l: s == expected for l, s in states.items()},
                go_ns=go["ns"],
                native_ns=na["ns"],
            )
        )
    runtime[gid] = summaries
save("decisions", out)
save("runtime", runtime)
gold = load("oracle")
design = load("design")
groups = defaultdict(list)
seen = set()
for gid, d in design.items():
    groups["all"].append(gid)
    key = (d["domain"], d["facts"])
    if key not in seen:
        groups["first_per_family"].append(gid)
    seen.add(key)
    for field, value in d.items():
        if value != "":
            groups[field + "=" + str(value)].append(gid)


def eligible(gid):
    return [x for x, v in gold[gid].items() if v["role"] in ["claim", "successor"]]


def evaluate(ids, p):
    counts = Counter()
    dep = det = 0
    collateral = []
    depths = []
    contr = [0, 0]
    for gid in ids:
        cells = graphs[gid]["cells"]
        changed = []
        for x in eligible(gid):
            y = gold[gid][x]["expected"]
            a = out[gid][p][x]
            counts[y, a] += 1
            if y == T and "a" in reach(cells, x, citations):
                dep += 1
                det += a == T
            if y == K and design[gid]["relation"] == "contradicts":
                contr[1] += 1
                contr[0] += a == K
            if a == T:
                changed.append(
                    ("bdefg".index(x) + 1) if design[gid]["scenario"] == "S12" else 1
                )
        depths.append(max(changed, default=0))
        collateral.append(len(changed))
    order = (K, T, U)
    matrix = [[counts[y, a] for a in order] for y in order]
    k, t, u = map(sum, matrix)
    n = k + t + u
    keep, retire, review = map(sum, zip(*matrix))
    automatic = keep + retire
    ok = counts[K, K] + counts[T, T]
    return dict(
        matrix=matrix,
        n=n,
        preservation=[counts[K, K], k],
        false_retirement=[counts[K, T], k],
        invalid_retention=[counts[T, K], t],
        dependency_recall=[det, dep],
        precision=[counts[T, T], retire],
        recall=[counts[T, T], t],
        contradiction_preservation=contr,
        workload=[review, n],
        unresolved=[review, n],
        coverage=[automatic, n],
        automatic_errors=[automatic - ok, automatic],
        accuracy=[ok + counts[U, U], n],
        retirements_per_graph=[sum(collateral), len(ids)],
        max_depth=max(depths),
        depth_distribution=dict(Counter(depths)),
    )


def retrieval(gid, r, phase):
    g = graphs[gid]
    cells = g["cells"]
    row = obs["native", r, gid, phase]
    fetched = byid(row["fetch"])
    active = {x for x, v in fetched.items() if v["status"] == "active"}
    ranked = list(byid(row["search"]))
    context = set(byid(row["a"])) | set(byid(row["b"]))
    frozen = reach(cells, "a", links) | reach(cells, "b", links)
    ev = {
        v["independent"]
        for v in gold[gid].values()
        if v["independent"] in cells and v["role"] in ["claim", "successor"]
    }
    target = {"S03": "b", "S16": "u"}.get(design[gid]["scenario"])
    measures = {}
    for n in (3, 5, 10):
        measures["correction" + str(n)] = [int(target in ranked[:n]), int(bool(target))]

    def check(key, want):
        for name, got in [
            ("search", set(ranked)),
            ("fetch", set(fetched)),
            ("context", context),
            ("active", active),
        ]:
            measures[key + "_" + name] = [len(want & got), len(want)]

    check("evidence", ev)
    check(
        "sufficient_source",
        {
            gold[gid][x]["independent"]
            for x in eligible(gid)
            if gold[gid][x]["expected"] == K and gold[gid][x]["independent"] in cells
        },
    )
    for label in (K, T, U):
        selected = {x for x in eligible(gid) if gold[gid][x]["expected"] == label}
        check(label, selected)
        measures[label + "_active_missing_search"] = [
            len((selected & active) - set(ranked)),
            len(selected & active),
        ]
    measures["context_graph"] = [len(frozen & context), len(frozen)]
    measures["links_unchanged"] = [
        sum(
            fetched[x].get("links")
            == obs["native", r, gid, "before"]["cr"][x].get("links")
            for x in cells
            if cells[x]["links"]
        ),
        sum(bool(v["links"]) for v in cells.values()),
    ]
    return measures


reads = {
    (g, r, p): retrieval(g, r, p)
    for g in graphs
    for r in [1, 2, 3]
    for p in ["before", "after"]
}


def aggregate(ids, r, phase):
    rows = [reads[g, r, phase] for g in ids]
    return {k: [sum(t) for t in zip(*(row[k] for row in rows))] for k in rows[0]}


def runtime_summary(ids):
    rr = [v for g in ids for v in runtime[g]]
    latency = {}
    for name in ("go", "native"):
        vals = sorted(v[name + "_ns"] for v in rr)
        latency[name] = dict(
            n=len(vals),
            median_ns=statistics.median(vals),
            p95_ns=vals[math.ceil(0.95 * len(vals)) - 1],
        )
    return dict(
        agreement=[sum(v["agree"] for v in rr), len(rr)],
        contract={
            l: [sum(v["contract"][l] for v in rr), len(rr)]
            for l in ["go", "native", "cr"]
        },
        latency=latency,
    )


scores = {
    key: {
        "graphs": len(ids),
        "observations": runtime_summary(ids),
        "layers": {
            p: evaluate(ids, p) for p in ("go", "native", "cr", "B", "C", "D", "E")
        },
        "retrieval": {p: aggregate(ids, 1, p) for p in ["before", "after"]},
    }
    for key, ids in groups.items()
}
save("metrics", scores)
save(
    "retrieval_resets",
    {
        r: {p: aggregate(list(graphs), r, p) for p in ["before", "after"]}
        for r in [1, 2, 3]
    },
)
print(scores["all"]["observations"])
for p in ("go", "B", "C", "D", "E"):
    print(p, scores["all"]["layers"][p])
print(scores["all"]["retrieval"])

# Direct edge controls exclude B's own A citation, which would mask link effects.
direct = defaultdict(Counter)
for gid, g in graphs.items():
    b = g["cells"]["b"]
    if "a" in citations(b):
        continue
    for l in b["links"]:
        if l["toId"] == "a":
            direct[l["relation"]][out[gid]["go"]["b"]] += 1
save("incoming_only", direct)
