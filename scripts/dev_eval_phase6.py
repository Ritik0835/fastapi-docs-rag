# Phase 6 dev evaluation through the live /ask logic (threshold + generator).
# DEV questions only. Saves after every question. Reruns retry only failed questions.
# On a Groq 429 (rate limit), waits 90 seconds and retries, up to 4 attempts.

import json
import time
from pathlib import Path

from src.api import AskRequest, ask
from scripts.run_baseline import dev_questions

EVAL = Path("data/eval")
OUT = Path("results/dev_eval_phase6.json")
PAUSE_SECONDS = 30
RETRY_SECONDS = 90
MAX_ATTEMPTS = 4


def dev_unanswerable():
    split = json.loads((EVAL / "split.json").read_text(encoding="utf-8"))
    dev_ids = set(split["unanswerable"]["dev"])
    rows = [json.loads(line) for line in (EVAL / "unanswerable.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    return [r for r in rows if r["id"] in dev_ids]


def load_done():
    if not OUT.exists():
        return {}
    return {r["id"]: r for r in json.loads(OUT.read_text(encoding="utf-8"))}


def save(records):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(list(records.values()), indent=2, ensure_ascii=False), encoding="utf-8")


def call_with_retry(question, row_id):
    """Return (output, error_text). Retries only on a 429 rate limit."""
    last_error = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return ask(AskRequest(question=question)), None
        except Exception as exc:
            cause = getattr(exc, "__context__", None)
            last_error = (
                f"{type(exc).__name__}: {type(cause).__name__}: {str(cause)[:120]}"
                if cause else type(exc).__name__
            )
            if "429" not in str(cause):
                return None, last_error
            print(f"  {row_id} rate limited, waiting {RETRY_SECONDS}s (attempt {attempt})")
            time.sleep(RETRY_SECONDS)
    return None, last_error


def main():
    groups = dev_questions()
    items = [(r, "answerable") for r in groups["synthetic"] + groups["hard"]]
    items += [(r, "unanswerable") for r in dev_unanswerable()]

    records = load_done()
    for row, group in items:
        if row["id"] in records and records[row["id"]]["error"] is None:
            continue

        out, error = call_with_retry(row["question"], row["id"])

        records[row["id"]] = {
            "id": row["id"],
            "group": group,
            "question": row["question"],
            "refused": out["refused"] if out else None,
            "refusal_source": out.get("refusal_source") if out else None,
            "citations_failed": out["citations_failed"] if out else None,
            "top_score": out.get("top_score") if out else None,
            "error": error,
        }
        save(records)
        print(f"{row['id']:>10} {group:12} refused={records[row['id']]['refused']} "
              f"source={records[row['id']]['refusal_source']} error={error}")

        # Threshold refusals return without calling Groq, so they need no pause.
        if out is None or out.get("refusal_source") != "threshold":
            time.sleep(PAUSE_SECONDS)

    report(list(records.values()))


def report(rows):
    ans = [r for r in rows if r["group"] == "answerable" and r["error"] is None]
    unans = [r for r in rows if r["group"] == "unanswerable" and r["error"] is None]
    errors = [r for r in rows if r["error"]]

    false_refusals = [r for r in ans if r["refused"]]
    correct_refusals = [r for r in unans if r["refused"]]
    missed = [r for r in unans if not r["refused"]]
    answered = [r for r in rows if r["refused"] is False and r["error"] is None]
    citation_fails = [r for r in answered if r["citations_failed"]]

    print("\n=== Phase 6 dev results ===")
    print(f"answerable dev:   {len(ans)}   false refusals: {len(false_refusals)} of {len(ans)}")
    print(f"   by threshold:  {sum(r['refusal_source'] == 'threshold' for r in false_refusals)}")
    print(f"   by generator:  {sum(r['refusal_source'] == 'generator' for r in false_refusals)}")
    print(f"unanswerable dev: {len(unans)}   correct refusals: {len(correct_refusals)} of {len(unans)}")
    print(f"   by threshold:  {sum(r['refusal_source'] == 'threshold' for r in correct_refusals)}")
    print(f"   by generator:  {sum(r['refusal_source'] == 'generator' for r in correct_refusals)}")
    print(f"   missed (answered anyway): {len(missed)}")
    print(f"citation failures among answered: {len(citation_fails)} of {len(answered)}")
    print(f"upstream errors: {len(errors)}")
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
