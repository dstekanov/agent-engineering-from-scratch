#!/usr/bin/env python3
"""Verify the archived outputs and replay HNSW from the frozen NPZ. Writes JSON to stdout."""

import hashlib
import json
import math
import platform
import re
from collections import Counter
from importlib.metadata import version
from pathlib import Path
from statistics import mean

import hnswlib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
K = 3
VECTOR_TOLERANCE = 5e-7
FIXTURE_HASHES = {
    "dataset.json": "9380a32ee7d0604284bb1566fa505c94e0fec04fecb6a3953dbab364fc9bf5b7",
    "queries.json": "4c20fd830f1e2a9de3de703e5e89f56ea6e7100ef48bc37fb563f27c2d09b2f6",
}
EMBEDDING_HASH = "56ecd51d9e5d12eb4e96186d0bcfec80452641f2840199efe8bb811fac97b1dc"
HNSW_PARAMETERS = {
    "space": "cosine", "M": 4, "ef_construction": 40, "ef_search": 10,
    "random_seed": 42, "num_threads": 1,
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def load_json(path):
    return json.loads((ROOT / path).read_bytes())


def sha256(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def tokens(text):
    return re.findall(r"\b\w+\b", text.lower())


def bm25_scores(dataset, queries):
    documents = [Counter(tokens(row["title"])) for row in dataset]
    lengths = [d.total() for d in documents]
    df = Counter(word for document in documents for word in document)
    idf = {word: math.log((len(dataset) - n + 0.5) / (n + 0.5)) for word, n in df.items()}
    floor = 0.25 * mean(idf.values())
    idf = {word: floor if weight < 0 else weight for word, weight in idf.items()}
    return [
        [
            sum(idf.get(word, 0) * document[word] * 2.5
                / (document[word] + 1.5 * (0.25 + 0.75 * length / mean(lengths)))
                for word in tokens(query["query"]))
            for document, length in zip(documents, lengths)
        ]
        for query in queries
    ]


def ranked(ids, scores, queries):
    return {
        query["id"]: sorted(zip(ids, map(float, scores[i])), key=lambda pair: (-pair[1], pair[0]))
        for i, query in enumerate(queries)
    }


def ranking_error(report, expected):
    require([q["query_id"] for q in report["queries"]] == list(expected), "raw query IDs/order")
    errors = []
    for query in report["queries"]:
        qid = query["query_id"]
        rows = query["ranking"]
        require([(row["rank"], row["id"]) for row in rows]
                == [(i, item) for i, (item, _) in enumerate(expected[qid], 1)], f"{qid} ranks or IDs")
        errors.extend(abs(row["score"] - pair[1]) for row, pair in zip(rows, expected[qid]))
    return max(errors)


def reciprocal(relevant, ids):
    return next((1 / rank for rank, doc_id in enumerate(ids, 1) if doc_id in relevant), 0.0)


def metrics(rankings, queries):
    rows = []
    for query in queries:
        ids = rankings[query["id"]][:K]
        hits = [item for item in ids if item in query["relevant_ids"]]
        rows.append({
            "query_id": query["id"], "top3": ids, "relevant_hits": hits,
            "recall_at_3": len(hits) / len(query["relevant_ids"]), "precision_at_3": len(hits) / K,
            "reciprocal_rank_at_3": reciprocal(query["relevant_ids"], ids),
        })
    return {
        "recall_at_3": mean(row["recall_at_3"] for row in rows),
        "precision_at_3": mean(row["precision_at_3"] for row in rows),
        "mrr_at_3": mean(row["reciprocal_rank_at_3"] for row in rows),
        "queries": rows,
    }


def main():
    data = load_json("dataset.json")
    queries = load_json("queries.json")
    bm25 = load_json("raw/bm25-results.json")
    cosine = load_json("raw/cosine-results.json")
    hnsw = load_json("raw/hnsw-results.json")
    require({path: sha256(path) for path in FIXTURE_HASHES}
            == bm25["input_sha256"] == cosine["input_sha256"] == FIXTURE_HASHES, "fixture hashes")
    require(sha256("raw/cosine-embeddings.npz") == hnsw["embeddings_sha256"] == EMBEDDING_HASH,
            "embedding archive SHA-256")
    require({key: hnsw[key] for key in HNSW_PARAMETERS} == HNSW_PARAMETERS, "HNSW parameters")
    require(version("hnswlib") == hnsw["version"] == "0.8.0", "HNSW library version")
    require(bm25["parameters"] == {"k1": 1.5, "b": 0.75, "epsilon": 0.25}, "BM25 parameters")

    with np.load(ROOT / "raw/cosine-embeddings.npz", allow_pickle=False) as archive:
        d = archive["document_embeddings"]
        q = archive["query_embeddings"]
        ids = archive["document_ids"].tolist()
        qids = archive["query_ids"].tolist()
    require(ids == [row["id"] for row in data] and qids == [row["id"] for row in queries], "vector IDs/order")
    require(d.shape == (10, 768) and q.shape == (3, 768) and d.dtype == q.dtype == np.float32,
            "embedding shapes/dtype")
    require(np.isfinite(d).all() and np.isfinite(q).all(), "finite embeddings")
    d64, q64 = d.astype(np.float64), q.astype(np.float64)
    dnorm, qnorm = np.linalg.norm(d64, axis=1), np.linalg.norm(q64, axis=1)
    norm_error = float(max(np.abs(dnorm - 1).max(), np.abs(qnorm - 1).max()))
    require(norm_error <= VECTOR_TOLERANCE, "unit vector norms")
    calculated = (q64 / qnorm[:, None]) @ (d64 / dnorm[:, None]).T

    bm25_ranked = ranked(ids, bm25_scores(data, queries), queries)
    exact_ranked = ranked(ids, calculated, queries)
    errors = {"bm25": ranking_error(bm25, bm25_ranked), "exact_cosine": ranking_error(cosine, exact_ranked)}
    errors["float32_dot_replay"] = ranking_error(cosine, ranked(ids, q @ d.T, queries))
    require(errors["bm25"] < 1e-12 and errors["exact_cosine"] <= VECTOR_TOLERANCE
            and errors["float32_dot_replay"] <= VECTOR_TOLERANCE, f"score comparison: {errors}")
    bm25_ids = {qid: [item for item, _ in order] for qid, order in bm25_ranked.items()}
    exact_ids = {qid: [item for item, _ in order] for qid, order in exact_ranked.items()}
    bm25_eval = metrics(bm25_ids, queries)
    bm25_eval["mrr_full"] = mean(reciprocal(qr["relevant_ids"], bm25_ids[qr["id"]]) for qr in queries)
    bm25_eval["mrr_positive_scores"] = mean(
        reciprocal(qr["relevant_ids"], [item for item, score in bm25_ranked[qr["id"]] if score > 0])
        for qr in queries
    )
    for key, field in (("mrr_full", "mrr"), ("recall_at_3", "mean_recall_at_3"),
                       ("precision_at_3", "mean_precision_at_3")):
        require(abs(bm25_eval[key] - bm25[field]) < 1e-12, f"BM25 {key}")
    for qr, row in zip(queries, bm25["queries"]):
        require(abs(reciprocal(qr["relevant_ids"], bm25_ids[qr["id"]]) - row["reciprocal_rank"]) < 1e-12,
                f"BM25 reciprocal rank for {qr['id']}")

    index = hnswlib.Index(space=HNSW_PARAMETERS["space"], dim=d.shape[1])
    index.init_index(max_elements=len(d), ef_construction=hnsw["ef_construction"],
                     M=hnsw["M"], random_seed=hnsw["random_seed"])
    index.add_items(d, np.arange(len(d)), num_threads=hnsw["num_threads"])
    index.set_ef(hnsw["ef_search"])
    found, distances = index.knn_query(q, k=K, num_threads=hnsw["num_threads"])

    require([qr["query_id"] for qr in hnsw["queries"]] == qids, "HNSW query IDs/order")
    replay, hnsw_ids, overlaps = [], {}, {}
    errors["hnsw_similarity_against_cosine"] = 0.0
    errors["hnsw_replay_distance"] = 0.0
    for i, qr in enumerate(hnsw["queries"]):
        qid = qr["query_id"]
        hnsw_ids[qid] = [row["id"] for row in qr["ranking"]]
        require(hnsw_ids[qid] == [ids[j] for j in found[i]] == exact_ids[qid][:K], f"{qid} HNSW order")
        overlaps[qid] = len(set(hnsw_ids[qid]) & set(exact_ids[qid][:K])) / K
        require(overlaps[qid] == qr["ann_recall_at_3"], f"{qid} ANN overlap")
        replay.append({"query_id": qid, "ranking": []})
        for row, label, replay_distance in zip(qr["ranking"], found[i], distances[i]):
            require(row["similarity"] == 1 - row["distance"], f"{qid} distance conversion")
            errors["hnsw_similarity_against_cosine"] = max(
                errors["hnsw_similarity_against_cosine"], abs(row["similarity"] - calculated[i, label])
            )
            errors["hnsw_replay_distance"] = max(
                errors["hnsw_replay_distance"], abs(row["distance"] - float(replay_distance))
            )
            replay[-1]["ranking"].append({"id": ids[label], "distance": float(replay_distance),
                                          "similarity": 1 - float(replay_distance)})
    require(errors["hnsw_similarity_against_cosine"] <= VECTOR_TOLERANCE, "HNSW vs exact cosine")
    require(errors["hnsw_replay_distance"] <= VECTOR_TOLERANCE, "HNSW replay distances")
    hnsw_eval = metrics(hnsw_ids, queries)
    hnsw_eval["ann_recall_at_3"] = mean(overlaps.values())
    require(hnsw_eval["ann_recall_at_3"] == hnsw["mean_ann_recall_at_3"], "macro ANN recall")
    return {
        "verification": "Independent arithmetic and HNSW replay from the original vectors",
        "environment": {"python": platform.python_version(), "os": platform.system(),
                        "machine": platform.machine(), "numpy": version("numpy"), "hnswlib": version("hnswlib")},
        "input_sha256": FIXTURE_HASHES | {"raw/cosine-embeddings.npz": EMBEDDING_HASH},
        "max_unit_norm_error": norm_error,
        "absolute_vector_tolerance": VECTOR_TOLERANCE,
        "max_absolute_errors": errors,
        "hnsw_replay_parameters": HNSW_PARAMETERS | {"capacity": len(ids), "k": K, "insertion_order": ids},
        "metrics": {"bm25": bm25_eval, "exact_cosine": metrics(exact_ids, queries), "hnsw": hnsw_eval},
        "ann_recall_by_query": overlaps,
        "hnsw_replay": replay,
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
