# Phase 6 threshold sweep on DEV questions only.
# Confidence = top cross-encoder score over the hybrid candidates (production config, row 4).
# Refuse when the top score is below the threshold.

import csv
import json
from pathlib import Path

from src.retrieval import hybrid_search, rerank_scored
from scripts.run_baseline import dev_questions

EVAL = Path("data/eval")
SCORES_OUT = Path("results/threshold_scores.csv")
SWEEP_OUT = Path("results/threshold_sweep.csv")


def dev_unanswerable():
    split = json.loads((EVAL / "split.json").read_text(encoding="utf-8"))
    dev_ids = set(split["unanswerable"]["dev"])
    rows = [json.loads(line) for line in (EVAL / "unanswerable.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r["id"] in dev_ids]


def top_score(question):
    return rerank_scored(question, hybrid_search(question, 20))[0][1]


def main():
    groups = dev_questions()
    answerable = groups["synthetic"] + groups["hard"]
    unanswerable = dev_unanswerable()

    scored = []
    for row in answerable:
        scored.append((row["id"], "answerable", top_score(row["question"])))
    for row in unanswerable:
        scored.append((row["id"], "unanswerable", top_score(row["question"])))

    SCORES_OUT.parent.mkdir(parents=True, exist_ok=True)
    with SCORES_OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "group", "top_score"])
        writer.writerows(scored)

    answer_scores = [s for _, g, s in scored if g == "answerable"]
    unans_scores = [s for _, g, s in scored if g == "unanswerable"]
    print(f"answerable dev: {len(answer_scores)}  unanswerable dev: {len(unans_scores)}")

    sweep = []
    for t in [x / 2 for x in range(-20, 21)]:
        correct = sum(1 for s in unans_scores if s < t)
        false = sum(1 for s in answer_scores if s < t)
        sweep.append((t, correct, len(unans_scores), false, len(answer_scores)))

    with SWEEP_OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["threshold", "correct_refusals", "unanswerable_total", "false_refusals", "answerable_total"])
        writer.writerows(sweep)

    print(f"\n{'threshold':>10} {'correct refusals':>20} {'false refusals':>16}")
    for t, c, ct, f, ft in sweep:
        print(f"{t:>10.1f} {f'{c} of {ct}':>20} {f'{f} of {ft}':>16}")
    print(f"\nWrote {SCORES_OUT} and {SWEEP_OUT}")


if __name__ == "__main__":
    main()
