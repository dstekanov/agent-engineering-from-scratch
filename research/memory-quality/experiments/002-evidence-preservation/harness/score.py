#!/usr/bin/env python3
"""Score fixture invariants from preserved Native replies and cluster snapshots."""

from collections import Counter
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "datasets/fixture.json").read_text())
LABELS = json.loads((ROOT / "datasets/labels.json").read_text())


def reply(row):
    message = json.loads(row["response_body"])["result"]
    return json.loads("".join(part["text"] for part in message["content"]))


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def refs(item):
    return set(item.get("evidenceRefs", []))


def content(key):
    return FIXTURE["claims"][key]["content"]


def ratio(actual, expected):
    return {"retained": sorted(actual & expected), "expected": sorted(expected)}


def same_fact(a, b):
    return all(a.get(k) == b.get(k) for k in ("title", "content", "kind", "scope", "subject", "status"))


def same_state(a, b):
    return {k: v for k, v in a.items() if k != "updatedAt"} == {
        k: v for k, v in b.items() if k != "updatedAt"
    }


def score(run):
    meta = json.loads((run / "manifest.json").read_text())
    label = LABELS["cases"][meta["arm"]]
    case = label["scenario"]
    trace = [row for phase in meta["phases"] for row in rows(run / phase["trace"])]
    tools = {}
    cluster = {}
    status = Counter()
    for row in trace:
        if row["type"] == "mcp":
            request = json.loads(row["request_body"])
            status[str(row["status"])] += 1
            if request["method"] == "tools/call":
                tools[row["step"]] = reply(row)
        if row["type"] == "kubernetes":
            cluster[row["step"]] = {entry["spec"]["id"]: entry for entry in row["response"]["items"]}

    def snapshot(step):
        return {item["id"]: item for item in tools[step]["items"]}

    def item(step, id="c1"):
        return snapshot(step)[id]

    def footprint(step):
        return {id: {"status": obj["status"], "refs": sorted(refs(obj)),
                     "supersedes": obj.get("supersedes", []), "content": obj["content"]}
                for id, obj in snapshot(step).items() if obj["kind"] != "note"}

    def historical(step, roots):
        seen, reachable = set(), set()
        pending = [id for root in roots for id in root.get("supersedes", [])]
        cells = snapshot(step)
        while pending:
            id = pending.pop()
            if id in seen or id not in cells:
                continue
            seen.add(id)
            reachable |= refs(cells[id]) & cells.keys()
            pending += cells[id].get("supersedes", [])
        return reachable

    result = {"arm": meta["arm"], "repetition": meta["repetition"], "http_status": dict(status),
              "tool_calls": len(tools), "tool_errors": {s: t["error"] for s, t in tools.items() if "error" in t}}
    valid = set(label.get("expected_valid", []))
    hist = set(label.get("expected_historical", []))

    if case in {"E01", "E03"}:
        active = [obj for obj in snapshot("after").values()
                  if obj["kind"] == "stable_fact" and obj["status"] == "active"]
        direct = set().union(*(refs(obj) for obj in active))
        after = footprint("after")
        result.update(direct=ratio(direct, valid), direct_ids=sorted(direct),
                      history=ratio(direct | historical("after", active), valid),
                      history_only_ids=sorted(historical("after", active) - direct),
                      false_attributions=sorted(direct - valid), after=after)
        if case == "E01":
            result["confirmation_ack"] = tools["confirmation"]
        else:
            result["report_only_native_unchanged"] = snapshot("before") == snapshot("after_report")
            result["report_only_cr_unchanged"] = cluster["before"] == cluster["after_report"]
            result["report"] = tools["report"]
            result["apply"] = tools["apply"]
    elif case == "E02":
        steps = ("after_omit", "after_replace", "after_union", "after_repeat")
        result.update(refs_by_step={s: item(s).get("evidenceRefs", []) for s in steps},
                      direct=ratio(refs(item("after_repeat")), valid),
                      false_attributions=sorted(refs(item("after_repeat")) - valid),
                      claim_mutation=not all(same_fact(item("before"), item(s)) for s in steps),
                      idempotent_state=same_state(item("after_union"), item("after_repeat")),
                      native_updated_at_equal=item("after_union")["updatedAt"] == item("after_repeat")["updatedAt"],
                      cr_revision_equal=cluster["after_union"]["c1"]["metadata"]["resourceVersion"] ==
                      cluster["after_repeat"]["c1"]["metadata"]["resourceVersion"])
    elif case in {"E04", "E05"}:
        cells = snapshot("after")
        active = [obj for obj in cells.values() if obj["kind"] == "stable_fact" and obj["status"] == "active"]
        expected_by_content = {content(k): set(v) for k, v in label.get("expected_by_claim",
                                {"corrected": list(valid)}).items()}
        valid = set().union(*expected_by_content.values())
        retained, false = set(), []
        for obj in active:
            allowed = expected_by_content.get(obj["content"], set())
            retained |= refs(obj) & allowed
            false.extend([obj["id"], ref] for ref in sorted(refs(obj) - allowed))
        result.update(after=footprint("after"), direct=ratio(retained, valid),
                      false_attributions=false, root_refs_still_fetchable=sorted(set(cells) & (valid | hist)),
                      history=ratio(historical("after", active), hist))
    elif case == "E06":
        final = snapshot("after")
        result.update(after={id: obj["status"] for id, obj in final.items()},
                      expected_cascade=all(final[id]["status"] == status
                                           for status in ("stale", "active")
                                           for id in label["expected_" + status]),
                      cascaded=tools["refute"]["cascaded"], refutation=final["e1"]["data"]["refuted"])
    elif case == "E07":
        a, b, final = item("snapshot_a"), item("snapshot_b"), item("after_b")
        committed, recovered = item("after_a"), item("after_serialized_union")
        acknowledgements = all(tools[s].get("status") == "updated" for s in ("write_a", "write_b"))
        result.update(same_snapshot=a == b, both_acknowledged=acknowledgements,
                      direct=ratio(refs(final), valid),
                      a_refs=sorted(refs(committed)), b_refs=sorted(refs(final)),
                      a_acknowledged_refs_lost=sorted(refs(committed) - refs(final)) if acknowledgements else [],
                      serialized_control=ratio(refs(recovered), valid),
                      claim_mutation=not all(same_fact(a, c) for c in (committed, final, recovered)),
                      false_attributions=sorted(refs(final) - valid))
    elif case == "E08":
        before, after = item("after_b"), item("after_a")
        active = [obj for obj in snapshot("after_a").values() if obj["status"] == "active"]
        corrected = [obj for obj in active if obj["content"] == content("corrected")]
        result.update(stale_ack=tools["stale_write"], direct=ratio(set().union(*(refs(o) for o in corrected)), valid),
                      false_attributions=[[obj["id"], ref] for obj in corrected for ref in sorted(refs(obj)-valid)],
                      before=footprint("after_b"), after=footprint("after_a"),
                      stale_claim_changed=not same_fact(before, after), stale_refs_changed=refs(before) != refs(after),
                      revived=before["status"] != "active" and after["status"] == "active",
                      active_list_ids=sorted(obj["id"] for obj in tools["active_list"]["items"]))
    elif case == "E09":
        denial_pairs = {"foreign_owner": ("owner_before", "owner_after", "private"),
                        "derived_to_human": ("human_before", "human_after", "human")}
        results = {s: {"denied": "error" in tools[s], "unchanged": snapshot(b) == snapshot(a)}
                   for s, (b, a, _) in denial_pairs.items() if s in label["expected_denials"]}
        dup = item("after_duplicates").get("evidenceRefs", [])
        result.update(authorization=results, unauthorized_mutations=sum(not v["unchanged"] for v in results.values()),
                      wrong_owner_fetch_count=len(snapshot("wrong_owner_fetch")),
                      repeat_idempotent=same_state(item("after_add"), item("after_retry")),
                      duplicated_ref_occurrences=len(dup) - len(set(dup)), duplicates=dup,
                      unresolvable_ref_stored="unresolved-event" in refs(item("after_unresolvable")),
                      unresolved_target_returned="unresolved-event" in snapshot("after_unresolvable"),
                      missing_target=tools["missing_target"], requested_missing_created="missing" in snapshot("after_missing"),
                      cross_subject=footprint("after_other"), retired=footprint("after_retired_target"),
                      caller_supplied_wrong_condition_refs=sorted(
                          refs(item("after_other")) - set(FIXTURE["claims"]["wet"]["support"])
                      ) if item("after_other")["content"] == content("wet") else [],
                      retired_ack=tools["retired_target"])
    elif case == "E10":
        before, after = snapshot("pre_restart"), snapshot("post_restart")
        cr_pre, cr_post = cluster["pre_restart"], cluster["post_restart"]
        revisions = {s: {"native_updated_at": item("read_"+s)["updatedAt"],
                         "cr_updated_at": cluster[s]["c1"]["spec"]["updatedAt"],
                         "resource_version": cluster[s]["c1"]["metadata"]["resourceVersion"],
                         "native_write_at": next(r["at"] for r in trace if r["step"] == s and r["type"] == "mcp")}
                     for s in ("version_1", "version_2")}
        v1, v2 = revisions.values()
        result.update(direct=ratio(refs(after["c1"]), valid),
                      stable_fields_equal=before.keys() == after.keys() and all(
                          {f: v for f, v in before[k].items() if f not in ("createdAt", "updatedAt", "staleAfter")} ==
                          {f: v for f, v in after[k].items() if f not in ("createdAt", "updatedAt", "staleAfter")} for k in before
                      ),
                      exact_native_equal=before == after,
                      native_timestamp_changes={
                          f: {k: [before[k].get(f), after[k].get(f)] for k in before.keys() & after.keys()
                              if before[k].get(f) != after[k].get(f)} for f in ("createdAt", "updatedAt", "staleAfter")
                      },
                      cr_specs_equal={k: v["spec"] for k, v in cr_pre.items()} == {k: v["spec"] for k, v in cr_post.items()},
                      cr_revisions_equal={k: v["metadata"]["resourceVersion"] for k, v in cr_pre.items()} ==
                      {k: v["metadata"]["resourceVersion"] for k, v in cr_post.items()},
                      same_second_writes=v1["native_write_at"][:19] == v2["native_write_at"][:19],
                      cr_timestamp_collision=v1["cr_updated_at"] == v2["cr_updated_at"],
                      distinct_cr_versions=v1["resource_version"] != v2["resource_version"],
                      revision_snapshots=revisions)
    return result


def main():
    source = Path(sys.argv[1])
    runs = [run for run in sorted(source.iterdir()) if (run / "manifest.json").is_file()]
    scored = [score(run) for run in runs if json.loads((run / "manifest.json").read_text())["status"] == "COMPLETE"]
    print(json.dumps({"runs": scored, "completed": len(scored),
                      "arm_counts": dict(Counter(r["arm"] for r in scored))}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
