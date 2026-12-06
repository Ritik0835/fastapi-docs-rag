# Ablation rows 5-7: hybrid plus reranker on each chunking variant, dev set only.
# Usage: python -m scripts.run_variant_ablation size150
# The variant environment variable is set before any src import, so each run is isolated.

import csv
import os
import sys

ROWS = {"size150": 5, "size500": 6, "noprefix": 7}
NAMES = {
    5: "Hybrid plus reranker, ~150-word chunks",
    6: "Hybrid plus reranker, ~500-word chunks",
    7: "Hybrid plus reranker, heading prefix off",
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ROWS:
        raise SystemExit("usage: python -m scripts.run_variant_ablation {size150,size500,noprefix}")

    variant = sys.argv[1]
    row_id = ROWS[variant]
    os.environ["FASTAPI_RAG_VARIANT"] = variant

    from src.retrieval import CHUNKS_PATH, load_chunks
    from scripts.run_baseline import dev_questions
    from scripts.run_ablation import FIELDS, OUTPUT, evaluate, load_existing

    section_of = {c["chunk_id"]: c["section_key"] for c in load_chunks(CHUNKS_PATH)}
    groups = dev_questions()
    dev = groups["synthetic"] + groups["hard"]

    r = evaluate("hybrid_rerank", dev, section_of)
    print(f"row {row_id} {NAMES[row_id]}: hit@5={r['hit@5_count']} hit@10={r['hit@10_count']} "
          f"MRR={r['mrr']} p50={r['p50_ms']}ms p95={r['p95_ms']}ms")

    table = load_existing()
    table[row_id] = {
        "row": row_id,
        "config": NAMES[row_id],
        "method": f"hybrid_rerank ({variant})",
        **{k: r[k] for k in FIELDS[3:]},
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for key in sorted(table):
            writer.writerow(table[key])
    print(f"Updated {OUTPUT}")


if __name__ == "__main__":
    main()
