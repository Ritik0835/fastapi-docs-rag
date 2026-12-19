# CI retrieval gate. Fails if dev hit@5 or MRR drops more than 3 points below results/baseline.json.
# Retrieval only: no Groq calls, so it never uses the daily API quota.

import json
import sys
from pathlib import Path

from src.retrieval import CHUNKS_PATH, load_chunks, search
from scripts.run_baseline import dev_questions, hit_at_k, reciprocal_rank

TOLERANCE = 0.03
BASELINE = json.loads(Path("results/baseline.json").read_text(encoding="utf-8"))


def evaluate(method, rows, section_of):
    hits, rrs = [], []
    for row in rows:
        ranked = search(row["question"], method, 10)
        hits.append(hit_at_k(ranked, row["gold"], section_of, 5))
        rrs.append(reciprocal_rank(ranked, row["gold"], section_of))
    n = len(rows)
    return sum(hits) / n, sum(rrs) / n


def main():
    section_of = {c["chunk_id"]: c["section_key"] for c in load_chunks(CHUNKS_PATH)}
    groups = dev_questions()
    dev = groups["synthetic"] + groups["hard"]
    failures = []

    for method in ["bm25", "dense"]:
        base = BASELINE[method]["combined_dev"]
        hit5, mrr = evaluate(method, dev, section_of)
        print(f"{method}: hit@5 {hit5:.4f} (baseline {base['hit@5']:.4f}), "
              f"MRR {mrr:.4f} (baseline {base['mrr']:.4f})", flush=True)
        if hit5 < base["hit@5"] - TOLERANCE:
            failures.append(f"{method} hit@5 dropped more than {TOLERANCE:.0%}")
        if mrr < base["mrr"] - TOLERANCE:
            failures.append(f"{method} MRR dropped more than {TOLERANCE:.0%}")

    if failures:
        print("GATE FAILED: " + "; ".join(failures))
        sys.exit(1)
    print("GATE PASSED")


if __name__ == "__main__":
    main()
