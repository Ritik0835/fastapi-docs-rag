# Phase 7 calibration set: 15 dev hard + 15 dev synthetic questions, answered by the live pipeline.
# Saves each answer with its cited passage text, for hand grading. DEV questions only.

import json
import random
import time
from pathlib import Path

from src.api import CHUNKS, AskRequest
from scripts.dev_eval_phase6 import call_with_retry
from scripts.run_baseline import dev_questions

OUT = Path("results/judge_calibration_answers.json")
PAUSE_SECONDS = 30


def answer_keys():
    rows = [json.loads(line) for line in Path("data/eval/hard.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    return {r["id"]: r["answer_key"] for r in rows}


def main():
    groups = dev_questions()
    keys = answer_keys()
    synthetic = list(groups["synthetic"])
    random.Random(7).shuffle(synthetic)

    sample = [(r, "hard") for r in groups["hard"]] + [(r, "synthetic") for r in synthetic[:15]]

    records = {}
    if OUT.exists():
        records = {r["id"]: r for r in json.loads(OUT.read_text(encoding="utf-8"))}

    for row, group in sample:
        if row["id"] in records and records[row["id"]]["error"] is None:
            continue

        out, error = call_with_retry(row["question"], row["id"])
        if out is None:
            print(f"{row['id']} FAILED: {error}")
            records[row["id"]] = {"id": row["id"], "group": group, "question": row["question"], "error": error}
        else:
            passages = [
                {"chunk_id": c["chunk_id"], "section": c["heading_path"], "text": CHUNKS[c["chunk_id"]]["text"]}
                for c in out["citations"]
            ]
            records[row["id"]] = {
                "id": row["id"], "group": group, "question": row["question"],
                "answer_key": keys.get(row["id"]),
                "answer": out["answer"], "refused": out["refused"],
                "refusal_source": out.get("refusal_source"),
                "citations_failed": out["citations_failed"], "passages": passages, "error": None,
            }
            print(f"{row['id']} {group} refused={out['refused']} citations_failed={out['citations_failed']}")

        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(list(records.values()), indent=2, ensure_ascii=False), encoding="utf-8")
        time.sleep(PAUSE_SECONDS)

    ok = sum(1 for r in records.values() if r["error"] is None)
    print(f"\n{ok} of {len(sample)} answered. Wrote {OUT}")


if __name__ == "__main__":
    main()
