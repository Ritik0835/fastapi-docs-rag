# Phase 5 ablation runner. Dev set only. Writes one row per config to results/ablation.csv.
# Re-running a config replaces its row; other rows are kept.

import csv
import statistics
import time
from pathlib import Path

from src.retrieval import CHUNKS_PATH, load_chunks, search_pipeline
from scripts.run_baseline import dev_questions, hit_at_k, reciprocal_rank

OUTPUT = Path("results/ablation.csv")
FIELDS = ["row", "config", "method", "n", "hit@5", "hit@5_count", "hit@10", "hit@10_count", "mrr", "p50_ms", "p95_ms"]

# Rows 1-4 use the current chunks. Rows 5-7 need re-ingested chunks (added later).
CONFIGS = [
    (1, "BM25 only", "bm25"),
    (2, "Dense only", "dense"),
    (3, "Hybrid (RRF)", "hybrid"),
    (4, "Hybrid plus reranker", "hybrid_rerank"),
]


def evaluate(method, rows, section_of):
    latencies, h5, h10, rr = [], [], [], []
    for row in rows:
        start = time.perf_counter()
        ranked = search_pipeline(row["question"], method, 10)
        latencies.append((time.perf_counter() - start) * 1000)
        h5.append(hit_at_k(ranked, row["gold"], section_of, 5))
        h10.append(hit_at_k(ranked, row["gold"], section_of, 10))
        rr.append(reciprocal_rank(ranked, row["gold"], section_of))
    latencies.sort()
    n = len(rows)
    return {
        "n": n,
        "hit@5": round(sum(h5) / n, 4),
        "hit@5_count": f"{int(sum(h5))} of {n}",
        "hit@10": round(sum(h10) / n, 4),
        "hit@10_count": f"{int(sum(h10))} of {n}",
        "mrr": round(sum(rr) / n, 4),
        "p50_ms": round(statistics.median(latencies), 2),
        "p95_ms": round(latencies[int(0.95 * (n - 1))], 2),
    }


def load_existing():
    if not OUTPUT.exists():
        return {}
    with OUTPUT.open(encoding="utf-8") as f:
        return {int(r["row"]): r for r in csv.DictReader(f)}


def main():
    section_of = {c["chunk_id"]: c["section_key"] for c in load_chunks(CHUNKS_PATH)}
    groups = dev_questions()
    dev = groups["synthetic"] + groups["hard"]
    table = load_existing()

    for row_id, name, method in CONFIGS:
        r = evaluate(method, dev, section_of)
        table[row_id] = {"row": row_id, "config": name, "method": method, **{k: r[k] for k in FIELDS[4:]}}
        print(f"row {row_id} {name:24} hit@5={r['hit@5_count']:10} hit@10={r['hit@10_count']:10} "
              f"MRR={r['mrr']} p50={r['p50_ms']}ms p95={r['p95_ms']}ms")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for row_id in sorted(table):
            writer.writerow(table[row_id])
    print(f"\nWrote {OUTPUT}")


if __name__ == "__main__":
    main()
