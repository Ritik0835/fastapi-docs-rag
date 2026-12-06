# Split each eval set into dev (for tuning) and test (for the final run only).
# Fixed seed makes the split reproducible. The script refuses to overwrite it.

import json
import random
from pathlib import Path

SEED = 2026
EVAL = Path("data/eval")
OUTPUT = EVAL / "split.json"
SETS = ["hard.jsonl", "unanswerable.jsonl", "synthetic.jsonl"]


def load(name):
    lines = (EVAL / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def split(rows):
    ids = sorted(row["id"] for row in rows)
    assert len(ids) == len(set(ids)), "duplicate ids found"
    random.Random(SEED).shuffle(ids)
    half = len(ids) // 2
    return {"dev": sorted(ids[:half]), "test": sorted(ids[half:])}


def main():
    if OUTPUT.exists():
        raise SystemExit(f"{OUTPUT} already exists. The split is fixed; do not regenerate it.")

    result = {}
    for name in SETS:
        rows = load(name)
        parts = split(rows)
        key = name.replace(".jsonl", "")
        result[key] = parts
        print(f"{key}: {len(rows)} total, {len(parts['dev'])} dev, {len(parts['test'])} test")

    OUTPUT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"\nWrote split to {OUTPUT}")


if __name__ == "__main__":
    main()
