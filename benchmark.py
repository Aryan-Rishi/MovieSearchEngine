"""Benchmark script for hybrid movie search latency."""

import statistics
import time

from elasticsearch import Elasticsearch
from sentence_transformers import SentenceTransformer

from config import ES_URL, ES_USER, ES_PASSWORD, ES_CA_CERT_PATH, INDEX_NAME, MODEL_NAME
from search import semantic_search, lexical_search, hybrid_search

QUERIES = [
    "tennis", "space exploration", "romantic comedy", "war drama",
    "artificial intelligence", "time travel", "heist", "zombie apocalypse",
    "superhero origin story", "courtroom thriller",
    "a detective solves a murder mystery in a small town",
    "friends go on a road trip across America",
    "love", "action", "horror", "documentary", "animated",
    "family adventure in the jungle", "alien invasion",
    "underdog sports team wins championship",
]

ITERATIONS = 5  # first is warmup
TOP_K = 10
NUM_CANDIDATES = 200


def _percentile(data, p):
    """Return the p-th percentile of data."""
    sorted_data = sorted(data)
    k = (len(sorted_data) - 1) * (p / 100)
    f = int(k)
    c = f + 1
    if c >= len(sorted_data):
        return sorted_data[f]
    return sorted_data[f] + (k - f) * (sorted_data[c] - sorted_data[f])


def benchmark_mode(name, search_fn, queries, iterations):
    """Run benchmark for a single search mode, return latency stats."""
    all_latencies = []
    for i in range(iterations):
        is_warmup = i == 0
        for q in queries:
            t0 = time.perf_counter()
            search_fn(q)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            if not is_warmup:
                all_latencies.append(elapsed_ms)

    if not all_latencies:
        return {}
    return {
        "mode": name,
        "queries": len(queries),
        "iterations": iterations - 1,
        "p50_ms": round(_percentile(all_latencies, 50), 1),
        "p95_ms": round(_percentile(all_latencies, 95), 1),
        "p99_ms": round(_percentile(all_latencies, 99), 1),
        "mean_ms": round(statistics.mean(all_latencies), 1),
    }


def main():
    print("Connecting to Elasticsearch...")
    es = Elasticsearch(
        ES_URL,
        basic_auth=(ES_USER, ES_PASSWORD),
        ca_certs=ES_CA_CERT_PATH if ES_CA_CERT_PATH else None,
    )
    assert es.ping(), "Cannot connect to Elasticsearch"

    count = es.count(index=INDEX_NAME)["count"]
    stats = es.indices.stats(index=INDEX_NAME)
    size_bytes = stats["indices"][INDEX_NAME]["total"]["store"]["size_in_bytes"]
    print(f"Index: {INDEX_NAME}  docs: {count:,}  size: {size_bytes / 1024 / 1024:.1f} MB")

    print("Loading model...")
    model = SentenceTransformer(MODEL_NAME)

    print(f"\nRunning {len(QUERIES)} queries x {ITERATIONS} iterations (first is warmup)...\n")

    results = []
    results.append(benchmark_mode(
        "lexical",
        lambda q: lexical_search(es, q, TOP_K, INDEX_NAME),
        QUERIES, ITERATIONS,
    ))
    results.append(benchmark_mode(
        "semantic",
        lambda q: semantic_search(es, model, q, TOP_K, INDEX_NAME, NUM_CANDIDATES),
        QUERIES, ITERATIONS,
    ))
    results.append(benchmark_mode(
        "hybrid",
        lambda q: hybrid_search(es, model, q, TOP_K, TOP_K, INDEX_NAME, final_top_k=TOP_K, num_candidates=NUM_CANDIDATES),
        QUERIES, ITERATIONS,
    ))

    print(f"{'Mode':<10} {'p50':>8} {'p95':>8} {'p99':>8} {'mean':>8}")
    print("-" * 42)
    for r in results:
        print(f"{r['mode']:<10} {r['p50_ms']:>7.1f}ms {r['p95_ms']:>7.1f}ms {r['p99_ms']:>7.1f}ms {r['mean_ms']:>7.1f}ms")


if __name__ == "__main__":
    main()
