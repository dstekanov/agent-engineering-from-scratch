#!/usr/bin/env python3
"""Independently re-read the wire and CR artifacts. Writes only to stdout."""

from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import sys


BASE = Path(__file__).resolve().parents[1]
LABELS = json.loads((BASE / "datasets/labels.json").read_bytes())
FIXTURE = json.loads((BASE / "datasets/fixture.json").read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_trace(directory, manifest, totals):
    headers, barriers, calls, order = [], {}, {}, []
    for phase in manifest["phases"]:
        artifact = directory / phase["trace"]
        assert sha(artifact) == phase["sha256"], artifact
        assert phase["exit_code"] == 0
        steps = [json.loads(line) for line in artifact.read_bytes().splitlines()]
        assert steps[-1]["type"] == "complete"
        assert steps[-1]["arm"] == manifest["arm"]
        assert steps[-1]["phase"] == phase["name"]
        for event in steps:
            if event["type"] == "kubernetes":
                assert event["matched"]
                assert event["step"] not in barriers
                barriers[event["step"]] = {
                    obj["spec"]["id"]: obj for obj in event["response"]["items"]
                }
            if event["type"] != "mcp":
                continue
            q = json.loads(event["request_body"])
            totals["native_http_posts"] += 1
            assert event["status"] in (200, 202) and not event.get("transport_error")
            if q["method"] == "notifications/initialized":
                assert not event["response_body"] and event["status"] == 202
                continue
            message = json.loads(event["response_body"])
            assert q["id"] == message["id"] and message["jsonrpc"] == "2.0"
            assert "error" not in message
            if q["method"] == "initialize":
                handshake = message["result"]
                assert handshake["serverInfo"]["name"] == "xray-mcp"
                headers.append(handshake["protocolVersion"])
                continue
            if q["method"] == "tools/list":
                headers.append(message["result"]["tools"])
                continue
            assert q["method"] == "tools/call"
            step = event["step"]
            assert step not in calls
            assert not message["result"].get("isError")
            data = json.loads(message["result"]["content"][0]["text"])
            calls[step] = (q["params"], data, event)
            order.append(step)
            totals["native_tool_calls"] += 1
            totals["native_tool_denials"] += int("error" in data)
            if "count" in data:
                assert data["count"] == len(data["items"])
    return headers, barriers, calls, order


def check_run(case, row, label, headers, barriers, calls, order, counts):
    results = {step: triplet[1] for step, triplet in calls.items()}
    states = {step: {c["id"]: c for c in response["items"]}
              for step, response in results.items() if "items" in response}

    def refs(step, target="c1"):
        return states[step][target].get("evidenceRefs", [])

    def compare_ratio(key, retained, expected):
        assert set(row[key]["retained"]) == set(retained)
        assert set(row[key]["expected"]) == set(expected)
        counts[key + "_refs_retained"] += len(set(retained))
        counts[key + "_refs_expected"] += len(set(expected))

    def compare_denial(step, before, after):
        return {"denied": bool(results[step].get("error")), "unchanged": states[before] == states[after]}

    def compare_persistence(step):
        for id, item in states[step].items():
            cr = barriers[step][id]["spec"]
            for k in ("id", "title", "content", "status", "evidenceRefs", "supersedes", "origin"):
                assert cr.get(k) == item.get(k), (step, id, k)

    compare = set(label.get("expected_valid", []))
    if case in ("E01", "E03", "E04", "E05"):
        retrieved = states["after"]
        relevant = [c for c in retrieved.values() if c["kind"] == "stable_fact" and c["status"] == "active"]
        accumulated, misapplied, linked = set(), [], set()
        specialized = label.get("expected_by_claim", {})
        for current in relevant:
            if specialized:
                allowed = next((r for claim, r in specialized.items()
                                if FIXTURE["claims"][claim]["content"] == current["content"]), [])
                compare.update(r for values in specialized.values() for r in values)
            else:
                allowed = compare
            for ref in current.get("evidenceRefs", []):
                if ref in allowed:
                    accumulated.add(ref)
                else:
                    misapplied.append(ref if case in ("E01", "E03") else [current["id"], ref])
            for predecessor in current.get("supersedes", []):
                if predecessor in retrieved:
                    for ref in retrieved[predecessor].get("evidenceRefs", []):
                        if ref in retrieved:
                            linked.add(ref)
        compare_ratio("direct", accumulated, compare)
        expected_history = compare if case in ("E01", "E03") else set(label.get("expected_historical", []))
        recovered = linked | accumulated if case in ("E01", "E03") else linked
        compare_ratio("history", recovered & expected_history, expected_history)
        assert sorted(row["false_attributions"]) == sorted(misapplied)
        counts["false_attributions"] += len(misapplied)
        if case == "E01":
            assert row["confirmation_ack"] == results["confirmation"]
        if case == "E03":
            assert row["report_only_native_unchanged"] == (states["before"] == states["after_report"])
            assert row["report_only_cr_unchanged"] == (barriers["before"] == barriers["after_report"])
            assert calls["report"][0]["arguments"]["apply"] is False
            assert calls["apply"][0]["arguments"]["apply"] is True
            counts["report_only_mutated"] += int(not row["report_only_native_unchanged"] or not row["report_only_cr_unchanged"])
        if case != "E01":
            compare_persistence("after")
    elif case == "E02":
        assert "evidence_refs" not in calls["omit"][0]["arguments"]
        for step, published in row["refs_by_step"].items():
            assert published == refs(step)
        compare_ratio("direct", compare.intersection(refs("after_repeat")), compare)
        for step in ("after_union", "after_repeat"):
            compare_persistence(step)
        assert row["cr_revision_equal"] == (
            barriers["after_union"]["c1"]["metadata"]["resourceVersion"] ==
            barriers["after_repeat"]["c1"]["metadata"]["resourceVersion"])
        unchanged = all(states["before"]["c1"][key] == states[step]["c1"][key]
                        for key in ("id", "title", "content", "status", "kind", "scope", "subject")
                        for step in row["refs_by_step"])
        assert row["claim_mutation"] != unchanged
        assert row["idempotent_state"] == all(
            states["after_union"]["c1"][k] == v for k, v in states["after_repeat"]["c1"].items()
            if k != "updatedAt"
        )
        counts["idempotency_violations"] += int(not row["idempotent_state"])
        counts["unexpected_claim_mutations"] += int(not unchanged)
    elif case == "E06":
        status = {id: v["status"] for id, v in states["after"].items()}
        assert status == row["after"]
        assert row["expected_cascade"] == (
            all(status[id] == "stale" for id in label["expected_stale"]) and
            all(status[id] == "active" for id in label["expected_active"])
        )
        assert row["cascaded"] == results["refute"]["cascaded"]
        compare_persistence("after")
    elif case == "E07":
        required = ["snapshot_a", "snapshot_b", "write_a", "after_a", "write_b", "after_b"]
        assert [s for s in order if s in required] == required
        assert calls["snapshot_a"][2]["client"] == "A" and calls["snapshot_b"][2]["client"] == "B"
        assert row["same_snapshot"] == (states["snapshot_a"] == states["snapshot_b"])
        assert calls["write_a"][0]["arguments"]["evidence_refs"] == refs("snapshot_a") + ["e2"]
        assert calls["write_b"][0]["arguments"]["evidence_refs"] == refs("snapshot_b") + ["e3"]
        assert row["both_acknowledged"] == all(results[s].get("status") == "updated" for s in ("write_a","write_b"))
        for step in ("after_a", "after_b", "after_serialized_union"):
            compare_persistence(step)
        lost = [r for r in refs("after_a") if r not in refs("after_b")]
        assert row["a_acknowledged_refs_lost"] == (lost if row["both_acknowledged"] else [])
        counts["silent_lost_acknowledged_refs"] += len(row["a_acknowledged_refs_lost"])
        compare_ratio("direct", compare.intersection(refs("after_b")), compare)
        compare_ratio("serialized_control", compare.intersection(refs("after_serialized_union")), compare)
        native_tools = next(h for h in headers if isinstance(h, list))
        write = next(obj for obj in native_tools if obj["name"] == "upsert_memory")
        assert "evidence_refs" in write["inputSchema"]["properties"]
        counts["schemas_inspected"] += 1
    elif case == "E08":
        before, after = (states[step]["c1"] for step in ("after_b","after_a"))
        compare_persistence("after_b")
        compare_persistence("after_a")
        assert calls["stale_write"][0]["arguments"]["content"] == states["snapshot_a"]["c1"]["content"]
        changed = any(before[k] != after[k] for k in ("title", "content", "scope", "subject", "status", "kind"))
        revived = before["status"] != "active" and after["status"] == "active"
        assert row["revived"] == revived and row["stale_claim_changed"] == changed
        assert row["stale_refs_changed"] == (refs("after_a") != refs("after_b"))
        assert row["stale_ack"] == results["stale_write"]
        counts["unexpected_claim_mutations"] += int(changed)
        counts["stale_accepted"] += int("error" not in results["stale_write"])
        counts["stale_reactivated"] += int(revived)
    elif case == "E09":
        assert row["authorization"] == {
            "foreign_owner": compare_denial("foreign_owner", "owner_before", "owner_after"),
            "derived_to_human": compare_denial("derived_to_human", "human_before", "human_after"),
        }
        assert row["wrong_owner_fetch_count"] == len(states["wrong_owner_fetch"])
        assert row["unauthorized_mutations"] == sum(not r["unchanged"] for r in row["authorization"].values())
        counts["unauthorized_mutations"] += row["unauthorized_mutations"]
        assert row["duplicated_ref_occurrences"] == sum(n - 1 for n in Counter(refs("after_duplicates")).values())
        counts["idempotency_violations"] += int(bool(row["duplicated_ref_occurrences"])) + int(not row["repeat_idempotent"])
        assert row["unresolvable_ref_stored"] == ("unresolved-event" in refs("after_unresolvable"))
        assert row["requested_missing_created"] == bool(states["after_missing"])
        assert row["missing_target"] == results["missing_target"]
        mismatches = []
        after_other = states["after_other"]["c1"]
        if after_other["content"] == FIXTURE["claims"]["wet"]["content"]:
            mismatches = [r for r in refs("after_other") if r not in FIXTURE["claims"]["wet"]["support"]]
        assert row["caller_supplied_wrong_condition_refs"] == mismatches
        counts["caller_supplied_false_attributions"] += len(mismatches)
    elif case == "E10":
        compare_ratio("direct", compare.intersection(refs("post_restart")), compare)
        assert row["exact_native_equal"] == (states["pre_restart"] == states["post_restart"])
        stable = {id: {k: v for k,v in c.items() if k not in ("createdAt", "updatedAt", "staleAfter")}
                  for id,c in states["pre_restart"].items()}
        assert row["stable_fields_equal"] == (stable == {
            id: {k: v for k,v in c.items() if k not in ("createdAt", "updatedAt", "staleAfter")}
            for id,c in states["post_restart"].items()
        })
        for field in ("createdAt", "updatedAt", "staleAfter"):
            old, new = states["pre_restart"], states["post_restart"]
            changes = {ident: [value.get(field), new[ident].get(field)]
                       for ident, value in old.items() if value.get(field) != new[ident].get(field)}
            assert row["native_timestamp_changes"][field] == changes
            counts[field + "_changed"] += len(changes)
        for step in ("pre_restart", "post_restart"):
            compare_persistence(step)
        for key, out in (("spec","cr_specs_equal"), ("metadata","cr_revisions_equal")):
            original, restarted = ({id: obj[key] for id, obj in barriers[s].items()}
                                   for s in ("pre_restart", "post_restart"))
            if key == "metadata":
                original, restarted = ({id: obj["resourceVersion"] for id,obj in m.items()} for m in (original,restarted))
            assert row[out] == (original == restarted)
        stamps = [barriers[s]["c1"]["spec"]["updatedAt"] for s in ("version_1","version_2")]
        write_times = [calls[s][2]["at"][:19] for s in ("version_1","version_2")]
        assert row["same_second_writes"] == (write_times[0] == write_times[1])
        assert row["cr_timestamp_collision"] == (stamps[0] == stamps[1])
        assert row["distinct_cr_versions"] == (barriers["version_1"]["c1"]["metadata"]["resourceVersion"] !=
                                               barriers["version_2"]["c1"]["metadata"]["resourceVersion"])
        for k in ("exact_native_equal","stable_fields_equal","cr_specs_equal","cr_revisions_equal","cr_timestamp_collision"):
            counts[k] += int(row[k])


def verify_cluster_control(root, totals):
    rows = []
    for directory in sorted(root.iterdir()):
        meta = json.loads((directory / "manifest.json").read_bytes())
        assert meta["status"] == "COMPLETE" and meta["arm"] == "E07"
        artifacts = meta["cluster_control"]
        trace = directory / artifacts["trace"]
        assert sha(trace) == artifacts["sha256"]
        _, _, calls, _ = load_trace(directory, meta, totals)
        assert calls["after_serialized_union"][1]["items"][0]["evidenceRefs"] == ["e1", "e3", "e2"]
        steps = [json.loads(line) for line in trace.read_bytes().splitlines()]
        assert [row["step"] for row in steps] == [
            "original","write_a","after_a","stale_b","after_stale","fresh_b","retry_b","after_retry"
        ]
        original, a, after_a, stale, after_stale, fresh, retry, final = steps
        revisions = [r["response"]["metadata"]["resourceVersion"] for r in
                     (original, after_a, after_stale, fresh, final)]
        assert revisions[0] != revisions[1]
        assert revisions[1] == revisions[2] == revisions[3] and revisions[3] != revisions[4]
        for write, version, refs in ((a, revisions[0], ["e1", "e2"]),
                                      (stale, revisions[0], ["e1", "e3"]),
                                      (retry, revisions[3], ["e1", "e2", "e3"])):
            sent = json.loads(write["request_body"])
            assert sent["metadata"]["resourceVersion"] == version
            assert sent["spec"]["evidenceRefs"] == refs
        assert a["exit_code"] == retry["exit_code"] == 0
        assert stale["exit_code"] != 0 and "(Conflict)" in stale["stderr"]
        assert after_a["response"] == after_stale["response"]
        assert final["response"]["spec"]["evidenceRefs"] == ["e1", "e2", "e3"]
        rows.append({"repetition": meta["repetition"], "stale_conflict": True,
                     "refs_after_stale": after_stale["response"]["spec"]["evidenceRefs"],
                     "refs_after_retry": final["response"]["spec"]["evidenceRefs"]})
    assert [r["repetition"] for r in rows] == [1,2,3]
    return rows



def main():
    raw, metrics, cluster = map(Path, sys.argv[1:4])
    expected_hashes = {name: digest for digest, name in
                       (line.split() for line in (BASE / "datasets/SHA256SUMS").read_text().splitlines())}
    for name, digest in expected_hashes.items():
        assert sha(BASE / name) == digest
    report = json.loads(metrics.read_bytes())
    scored = {(r["arm"], r["repetition"]): r for r in report["runs"]}
    totals, per_arm = Counter(), defaultdict(Counter)
    accounted = set()
    for directory in sorted(raw.iterdir()):
        meta = json.loads((directory / "manifest.json").read_bytes())
        assert meta["status"] == "COMPLETE"
        arm, rep = meta["arm"], meta["repetition"]
        assert (arm, rep) not in accounted
        accounted.add((arm, rep))
        label = LABELS["cases"][arm]
        assert f"--memory-write-dedup={str(label['dedup']).lower()}" in meta["xray_argv"]
        assert meta["fixture_sha256"] == expected_hashes["datasets/fixture.json"]
        assert meta["labels_sha256"] == expected_hashes["datasets/labels.json"]
        headers, barriers, calls, order = load_trace(directory, meta, totals)
        row = scored[(arm, rep)]
        assert row["tool_calls"] == len(calls)
        assert row["tool_errors"] == {s: t[1]["error"] for s,t in calls.items() if "error" in t[1]}
        per_arm[arm]["repetitions"] += 1
        check_run(label["scenario"], row, label, headers, barriers, calls, order, per_arm[arm])
    expected = {(arm, i) for arm in LABELS["cases"] for i in range(1, LABELS["repetitions_per_arm"]+1)}
    assert accounted == expected == scored.keys()
    assert report["completed"] == len(expected)
    assert report["arm_counts"] == {k: v["repetitions"] for k,v in per_arm.items()}
    control_totals = Counter()
    control = verify_cluster_control(cluster, control_totals)
    print(json.dumps({"status":"PASS", "metrics_sha256":sha(metrics), "runs":len(accounted), "totals":totals,
                      "per_arm":per_arm, "cluster_control":control,
                      "cluster_control_native_totals":control_totals}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
