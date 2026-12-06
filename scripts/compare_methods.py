# Find dev questions where BM25 and dense disagree, for the failure analysis.
# Shows the gold section and each method's top result.

import json
from pathlib import Path

from src.retrieval import CHUNKS_PATH, load_chunks, search

EVAL = Path("data/eval")


def dev_rows():
    split = json.loads((EVAL / "split.json").read_text(encoding="utf-8"))
    rows = []
    for name in ["hard", "synthetic"]:
        dev_ids = set(split[name]["dev"])
        for line in (EVAL / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row["id"] in dev_ids:
                rows.append(row)
    return rows

def is_gold(section, gold):
    """True if the section is a gold section or a child of one."""
    return any(section == g or section.startswith(g + " > ") for g in gold)


def main():
    section_of = {c["chunk_id"]: c["section_key"] for c in load_chunks(CHUNKS_PATH)}
    bm25_wins, dense_wins = [], []

    for row in dev_rows():
        gold = set(row.get("gold_sections") or [row["section_key"]])
        bm25 = search(row["question"], "bm25", 5)
        dense = search(row["question"], "dense", 5)
        bm25_hit = any(is_gold(section_of[c], gold) for c in bm25)
        dense_hit = any(is_gold(section_of[c], gold) for c in dense)
        if bm25_hit and not dense_hit:
            bm25_wins.append((row, bm25, dense))
        elif dense_hit and not bm25_hit:
            dense_wins.append((row, bm25, dense))

    for title, cases in [("BM25 finds it, dense misses", bm25_wins), ("Dense finds it, BM25 misses", dense_wins)]:
        print(f"\n=== {title}: {len(cases)} questions ===")
        for row, bm25, dense in cases[:6]:
            print(f"\n{row['id']}: {row['question']}")
            print(f"  gold:  {row.get('gold_sections') or row['section_key']}")
            print(f"  bm25 top-1:  {section_of[bm25[0]]}")
            print(f"  dense top-1: {section_of[dense[0]]}")


if __name__ == "__main__":
    main()
