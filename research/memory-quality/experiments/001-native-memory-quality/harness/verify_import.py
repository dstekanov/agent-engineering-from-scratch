#!/usr/bin/env python3
"""Read-only check of the imported run, independent of calculate_metrics.py."""

import csv
import hashlib
import json
import math
from collections import Counter
from itertools import product
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
KS = (1, 3, 5, 10)
REPETITIONS = (1, 2, 3)
LABELED_FIELDS = ("relevant_ids", "essential_ids", "acceptable_support_ids", "conflicting_ids")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_json(path):
    return json.loads((ROOT / path).read_text())


def load_rows(path):
    return [json.loads(line) for line in (ROOT / path).read_text().splitlines() if line.strip()]


def verify_files(entries):
    for path, metadata in entries.items():
        data = (ROOT / path).read_bytes()
        require(hashlib.sha256(data).hexdigest() == metadata["sha256"], f"{path}: SHA-256")
        require(len(data) == metadata.get("bytes", len(data)), f"{path}: size")


def read_csv(path):
    with (ROOT / path).open(newline="") as stream:
        return list(csv.DictReader(stream))


def compare(expected, recorded, label):
    require(expected.keys() == recorded.keys(), f"{label}: columns")
    for field, value in expected.items():
        saved = recorded[field]
        if value is None:
            matches = saved in (None, "")
        elif isinstance(value, float):
            matches = math.isclose(value, float(saved), rel_tol=0, abs_tol=1e-12)
        elif isinstance(value, int):
            matches = value == float(saved)
        else:
            matches = value == saved
        require(matches, f"{label}: {field}: expected {value}, recorded {saved}")


def discounted_gain(gains):
    return math.fsum(gain / math.log2(rank + 1) for rank, gain in enumerate(gains, 1))


def score(group, labels):
    rankings = [(row["query_id"], row["ids"] or []) for row in group]
    precision, recall, hit, reciprocal, complete, ndcg = [], [], [], [], [], []
    rank_one_conflicts, conflicts, exception, multihop = {}, {}, [], []
    for position, (qid, ranked) in enumerate(rankings):
        relevant, required, support, conflicting = (set(labels[qid][field]) for field in LABELED_FIELDS)
        matches = [rank for rank, cell in enumerate(ranked, 1) if cell in relevant]
        precision.append(len(matches) / (len(ranked) or 1))
        if relevant:
            recall.append(len(matches) / len(relevant))
            hit.append(bool(matches))
            reciprocal.append(1 / matches[0] if matches else 0)
        if required:
            complete.append(required <= set(ranked))
        gains = dict.fromkeys(support, 1) | dict.fromkeys(relevant, 2) | dict.fromkeys(required, 3)
        if gains:
            ideal = sorted(gains.values(), reverse=True)[:group[0]["k"]]
            actual = (gains.get(cell, 0) for cell in ranked)
            ndcg.append(discounted_gain(actual) / discounted_gain(ideal))
        misleading = conflicting - (relevant | support)
        conflicts[position] = not misleading.isdisjoint(ranked)
        rank_one_conflicts[position] = bool(ranked and ranked[0] in misleading)
        if qid in {"Q04", "Q09", "Q18"}:
            exception.append(not required.isdisjoint(ranked))
        if qid == "Q10":
            multihop.append(required <= set(ranked))

    condition = [i for i, (qid, _) in enumerate(rankings) if qid in {"Q03", "Q04"}]
    temporal = [i for i, (qid, _) in enumerate(rankings) if qid in {"Q05", "Q07"}]
    condition_hits = [not set(labels[rankings[i][0]]["relevant_ids"]).isdisjoint(rankings[i][1])
                      for i in condition]
    require((len(recall), len(complete), len(condition), len(temporal)) == (57, 57, 6, 6),
            "scoring denominators")
    for i, (qid, _) in enumerate(rankings):
        require(qid not in {"Q13", "Q16"} or not conflicts[i], f"{qid}: overlapping conflict")
    metrics = {
        "arm": group[0]["arm"], "k": group[0]["k"], "attempts": len(group),
        "successes": len(group), "tool_errors": 0, "tool_error_rate": 0.0,
        "empty_result_rate": mean(not ranks for _, ranks in rankings),
        "hit_at_k": mean(hit), "precision_at_k": mean(precision), "recall_at_k": mean(recall),
        "mrr": mean(reciprocal), "all_required_evidence_recall": mean(complete), "ndcg_at_k": mean(ndcg),
        "condition_query_observations": len(condition), "condition_correct_hit_at_k": mean(condition_hits),
        "condition_mismatch_rank1_rate": mean(rank_one_conflicts[i] for i in condition),
        "condition_mismatch_within_k_rate": mean(conflicts[i] for i in condition),
        "temporal_query_observations": len(temporal), "temporal_mismatch_rate": mean(conflicts[i] for i in temporal),
        "misleading_evidence_exposure_rate": mean(conflicts.values()),
        "required_exception_query_observations": len(exception), "required_exception_retrieval_rate": mean(exception),
        "multi_hop_observations": len(multihop), "multi_hop_completion_rate": mean(multihop),
    }
    times = sorted(row["latency_ms"] for row in group)
    latency = {
        "arm": metrics["arm"], "k": metrics["k"], "n": len(times),
        "median_ms": median(times), "p95_ms": times[math.ceil(0.95 * len(times)) - 1],
        "p99_ms": None, "min_ms": times[0], "max_ms": times[-1],
    }
    print(f"{metrics['arm'][0]} K={metrics['k']:2} | "
          f"all-required {sum(complete)}/{len(complete)} | "
          f"condition rank 1 {sum(rank_one_conflicts[i] for i in condition)}/{len(condition)} | "
          f"condition within K {sum(conflicts[i] for i in condition)}/{len(condition)} | "
          f"temporal {sum(conflicts[i] for i in temporal)}/{len(temporal)} | "
          f"misleading {sum(conflicts.values())}/{len(group)}")
    return metrics, latency


def main():
    dataset = load_json("datasets/manifest.json")
    manifest = load_json("results/experiment_manifest.json")
    receipt = load_json("results/verification.json")
    require(dataset["files"] == manifest["dataset_hashes"] == receipt["dataset"]["files"],
            "dataset hash declarations")
    verify_files({f"datasets/{name}": info for name, info in dataset["files"].items()})
    graph = load_json("datasets/graph/manifest.json")
    verify_files({f"datasets/graph/{name}": {"sha256": digest} for name, digest in graph["sha256"].items()})
    historical = {row["path"]: (row["sha256"], row["bytes"]) for row in manifest["results_files"]}
    require(historical == {row["path"]: (row["sha256"], row["bytes"]) for row in receipt["artifacts"]},
            "run manifest and historical verification disagree")
    require("results/environment.json" in historical and not (ROOT / "results/environment.json").exists(),
            "environment original is restricted; use environment.public.json")
    verify_files({path: {"sha256": digest, "bytes": size} for path, (digest, size) in historical.items()
                  if path != "results/environment.json"})

    cells = {row["id"]: row for row in load_rows("datasets/corpus.jsonl")}
    queries = {row["query_id"]: row for row in load_rows("datasets/queries.jsonl")}
    labels = {row["query_id"]: row for row in load_rows("datasets/ground_truth.jsonl")}
    require(len(cells) == 50 and len(queries) == 20 and queries.keys() == labels.keys(), "fixture counts")
    for label in labels.values():
        require(all(set(label[field]) <= cells.keys() for field in LABELED_FIELDS), label["query_id"])
    q13, q16 = labels["Q13"], labels["Q16"]
    require(set(q13["conflicting_ids"]) == {"refuted-cache"}
            <= set(q13["relevant_ids"]) & set(q13["acceptable_support_ids"]), "Q13 historical overlap")
    require(not q16["conflicting_ids"] and set(q16["essential_ids"]) == {"condition-db-staging", "condition-db-prod"}
            <= set(q16["relevant_ids"]), "Q16 both conditions relevant")

    tables = [
        load_json("results/metrics.json")["groups"],
        read_csv("results/metrics.csv"),
        read_csv("results/latency.csv"),
    ]
    by_table = [{(row["arm"], int(row["k"])): row for row in table} for table in tables]
    expected = set(product((arm["name"] for arm in manifest["arms"]), KS))
    require(len(expected) == 8 and all(len(table) == 8 for table in tables)
            and all(table.keys() == expected for table in by_table), "aggregate group coverage")
    for arm in manifest["arms"]:
        name = arm["name"]
        arm_path = f"results/arms/{name}"
        written = load_rows(f"{arm_path}/ingestion_receipts.jsonl")
        require(Counter(row["id"] for row in written) == Counter(cells.keys()), f"{name} fixture writes")
        require(all(row["status"] in {"created", "updated"} and row["id"] == row["returned_id"] and not row.get("error")
                    for row in written), f"{name} fixture write identity")
        rows = load_rows(f"{arm_path}/retrieval_results.jsonl")
        require(Counter((row["query_id"], row["repetition"], row["k"]) for row in rows)
                == Counter(product(queries, REPETITIONS, KS)), f"{name} retrieval coverage")
        for row in rows:
            ranked = row["ids"] or []
            require(not row.get("error") and row["arm"] == name and row["run_id"] in arm["run_ids"]
                    and row["query"] == queries[row["query_id"]]["query"], f"{name} request provenance")
            require(ranked == [item["id"] for item in row["items"] or []]
                    and len(set(ranked)) == len(ranked) == row["count"] <= row["k"]
                    and all(cells[cell]["scope"] == "public" for cell in ranked), f"{name} ordered result IDs")
            require(bool(ranked) == (row["query_id"] != "Q12"), f"{name} Q12 empty-result behavior")
        for k in KS:
            metrics, latency = score([row for row in rows if row["k"] == k], labels)
            for table, recomputed in zip(by_table, (metrics, metrics, latency)):
                compare(recomputed, table[name, k], f"{name} K={k}")
    print("PASS: 480 searches, 100 writes, 8 metric groups and 8 latency groups; all adjusted subsets matched.")


if __name__ == "__main__":
    main()
