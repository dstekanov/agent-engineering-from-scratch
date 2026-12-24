"""Offline only. No scenario metadata, text, IDs other than graph references, or labels."""

K, T, U = "KEEP_ACTIVE", "RETIRE", "REQUIRES_REEVALUATION"


def decide(policy, graph, root):
    assert policy in "BCDE"
    refs = {x: set(cell["evidenceRefs"]) for x, cell in graph.items()}
    # Structural loss of support can pass through a protected source document.
    # Its assertion can lose support while the document stays available.
    lost = {root}
    if policy in "DE":
        while True:
            new = {x for x, parents in refs.items() if parents and parents <= lost}
            if new <= lost:
                break
            lost |= new

    result = {}
    for x, cell in graph.items():
        if x == root or cell["status"] != "active":
            continue
        if cell["origin"] != "derived":
            result[x] = K
            continue
        incoming = [l["relation"] for l in cell["links"] if l["toId"] == root]
        outgoing = any(l["toId"] == x for l in graph[root]["links"])
        if policy in "BC":
            causal = set(incoming) & {"triggers", "explains", "caused_by"}
            result[x] = T if root in refs[x] or (policy == "C" and causal) else K
        elif x in lost:
            result[x] = T
        elif policy == "E" and (refs[x] & lost or incoming or outgoing):
            result[x] = U
        else:
            result[x] = K

    if policy == "E":
        while True:
            hold = {x for x, label in result.items() if label == U}
            pending = {
                x
                for x, label in result.items()
                if label == K and graph[x]["origin"] == "derived" and refs[x] & hold
            }
            if not pending:
                break
            for x in pending:
                result[x] = U
    return result
