# Baseline retrieval metrics on DEV questions only. Test IDs are never read here.

import json
import statistics
import time
from pathlib import Path

from src.retrieval import CHUNKS_PATH, load_chunks, search

EVAL = Path("data/eval")
OUTPUT = Path("results/baseline.json")


def load_jsonl(name):
    lines = (EVAL / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def dev_questions():
    split = json.loads((EVAL / "split.json").read_text(encoding="utf-8"))
    groups = {}
    for name in ["synthetic", "hard"]:
        dev_ids = set(split[name]["dev"])
        rows = []
        for row in load_jsonl(f"{name}.jsonl"):
            if row["id"] not in dev_ids:
                continue
            gold = row.get("gold_sections") or [row["section_key"]]
            rows.append({"id": row["id"], "question": row["question"], "gold": set(gold)})
        groups[name] = rows
    return groups


def is_gold(section, gold):
    """True if the section is a gold section or a child of one."""
    return any(section == g or section.startswith(g + " > ") for g in gold)


def hit_at_k(retrieved, gold, section_of, k):
    return float(any(is_gold(section_of[c], gold) for c in retrieved[:k]))


def reciprocal_rank(retrieved, gold, section_of):
    for rank, c in enumerate(retrieved, start=1):
        if is_gold(section_of[c], gold):
            return 1.0 / rank
    return 0.0

def evaluate(method, rows, section_of):
    latencies, h5, h10, rr = [], [], [], []
    for row in rows:
        start = time.perf_counter()
        ranked = search(row["question"], method, 10)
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


def main():
    section_of = {c["chunk_id"]: c["section_key"] for c in load_chunks(CHUNKS_PATH)}
    groups = dev_questions()
    results = {}

    for method in ["bm25", "dense"]:
        results[method] = {}
        for name, rows in groups.items():
            results[method][name] = evaluate(method, rows, section_of)
        combined = groups["synthetic"] + groups["hard"]
        results[method]["combined_dev"] = evaluate(method, combined, section_of)
        r = results[method]["combined_dev"]
        print(f"{method:6} n={r['n']} hit@5={r['hit@5_count']} hit@10={r['hit@10_count']} "
              f"MRR={r['mrr']} p50={r['p50_ms']}ms p95={r['p95_ms']}ms")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nWrote {OUTPUT}")


if __name__ == "__main__":
    main()
