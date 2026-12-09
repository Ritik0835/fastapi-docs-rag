# Phase 7 failure taxonomy on DEV records. Classifies each false refusal and citation failure.
# Retrieval miss: no gold section in the top 5 reranked passages.
# Generator refusal: gold section was retrieved, but the model refused anyway.

import json
from collections import Counter
from pathlib import Path

from src.retrieval import hybrid_search, rerank_scored, CHUNKS_PATH, load_chunks
from scripts.run_baseline import dev_questions

RESULTS = Path("results/dev_eval_phase6.json")
OUT = Path("results/failure_taxonomy.json")


def gold_map():
    golds = {}
    for name, rows in dev_questions().items():
        for r in rows:
            golds[r["id"]] = set(r.get("gold") or [])
    return golds


def top5_sections(question, section_of):
    scored = rerank_scored(question, hybrid_search(question, 20))
    return [section_of[c] for c, _ in scored[:5]]


def is_gold(section, gold):
    return any(section == g or section.startswith(g + " > ") for g in gold)


def main():
    section_of = {c["chunk_id"]: c["section_key"] for c in load_chunks(CHUNKS_PATH)}
    golds = gold_map()
    records = json.loads(RESULTS.read_text(encoding="utf-8"))

    rows = []
    for r in records:
        if r["error"] or r["group"] != "answerable" or not r["refused"]:
            continue
        gold = golds.get(r["id"], set())
        if not gold:
            continue
        retrieved = top5_sections(r["question"], section_of)
        hit = any(is_gold(s, gold) for s in retrieved)
        rows.append({
            "id": r["id"],
            "question": r["question"],
            "label": "generator refusal" if hit else "retrieval miss",
            "refusal_source": r["refusal_source"],
        })

    counts = Counter(x["label"] for x in rows)
    print("False refusals (answerable, refused):", len(rows))
    for label, n in counts.most_common():
        print(f"  {label}: {n}")
    print()
    for x in rows:
        print(f"{x['id']:10} {x['label']:18} source={x['refusal_source']}  {x['question'][:70]}")

    OUT.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
