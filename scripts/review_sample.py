# Pick 50 random synthetic questions and write them with their source text for hand-checking.

import json
import random
from pathlib import Path

from src.retrieval import CHUNKS_PATH, load_chunks

SYNTHETIC = Path("data/eval/synthetic.jsonl")
OUTPUT = Path("results/synthetic_review.md")

rows = [json.loads(line) for line in SYNTHETIC.read_text(encoding="utf-8").splitlines() if line.strip()]
chunks = {c["chunk_id"]: c for c in load_chunks(CHUNKS_PATH)}

random.Random(7).shuffle(rows)
sample = rows[:50]

lines = ["# Synthetic question review", "", "For each item, decide KEEP or DROP.", ""]
for number, row in enumerate(sample, start=1):
    chunk = chunks[row["chunk_id"]]
    lines += [
        f"## {number}. {row['id']}",
        "",
        f"**Question:** {row['question']}",
        "",
        f"**Section:** {row['section_key']}",
        "",
        "**Passage:**",
        "",
        chunk["text"],
        "",
        "---",
        "",
    ]

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text("\n".join(lines), encoding="utf-8")
print(f"Wrote 50 items to {OUTPUT}")
