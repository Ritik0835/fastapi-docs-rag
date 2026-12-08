# Judge calibration: grade the 10 hand-labeled items with a different model (qwen/qwen3.8-27b).
# Hand labels are fixed below and are never changed by the judge.
# Answer items are judged on their cited passages. Refusal items are judged on the top
# 5 passages the retriever found, so the judge can check whether the docs covered the topic.

import csv
import json
import re
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

from src.api import CHUNKS
from src.retrieval import hybrid_search, rerank_scored

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
JUDGE_MODEL = "qwen/qwen3.8-27b"
ANSWERS = Path("results/judge_calibration_answers.json")
OUT = Path("results/judge_vs_hand.csv")
PAUSE_SECONDS = 40
RETRY_SECONDS = 90

# From results/judge_calibration_hand_labels.md. Do not edit after seeing judge output.
HAND = {
    "hard-001": "Wrong", "hard-002": "Wrong", "hard-003": "Correct", "hard-006": "Correct",
    "hard-009": "Correct", "hard-013": "Correct", "hard-022": "Correct", "hard-024": "Wrong",
    "hard-025": "Wrong", "hard-029": "Wrong",
}

RUBRIC = """You grade one answer from a FastAPI documentation assistant.
Use ONLY the passages below. Do not use outside knowledge.

Labels:
- Correct: the answer is right and every claim is stated in the passages.
- Partly: mostly right, but at least one claim is not in the passages, or something important is missing.
- Wrong: the answer is false, or contradicts the passages.

If the assistant REFUSED (answer is REFUSAL), the label is:
- Correct: none of the passages answer the question, so refusing was right.
- Wrong: at least one passage answers the question, so refusing was wrong.

Reply with exactly one word: Correct, Partly, or Wrong.

Question: {question}
Answer: {answer}
Passages:
{passages}
"""


def retrieved_passages(question):
    scored = rerank_scored(question, hybrid_search(question, 20))
    return [CHUNKS[chunk_id]["text"] for chunk_id, _ in scored[:5]]


def judge(question, answer, passages):
    prompt = RUBRIC.format(
        question=question,
        answer=answer,
        passages="\n\n---\n\n".join(passages) if passages else "(no passages)",
    )
    key = __import__("os").environ["GROQ_API_KEY"]
    for _ in range(4):
        response = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": JUDGE_MODEL,
                "temperature": 0,
                "max_completion_tokens": 512,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60,
        )
        if response.status_code == 429:
            print("  rate limited, waiting 90s")
            time.sleep(RETRY_SECONDS)
            continue
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"]
        found = re.findall(r"\b(Correct|Partly|Wrong)\b", text)
        return (found[-1] if found else "UNPARSED"), text
    return "ERROR", "rate limit persisted after 4 tries"


def main():
    records = {r["id"]: r for r in json.loads(ANSWERS.read_text(encoding="utf-8"))}
    rows = []

    for qid, hand in HAND.items():
        r = records[qid]
        if r["refused"]:
            answer = "REFUSAL"
            passages = retrieved_passages(r["question"])
        else:
            answer = r["answer"]
            passages = [p["text"] for p in r.get("passages", [])]

        label, raw = judge(r["question"], answer, passages)
        rows.append({"id": qid, "hand": hand, "judge": label, "match": label == hand, "judge_raw": raw[:200]})
        print(f"{qid:10} hand={hand:8} judge={label:8} {'MATCH' if label == hand else 'differs'}")
        time.sleep(PAUSE_SECONDS)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "hand", "judge", "match", "judge_raw"])
        writer.writeheader()
        writer.writerows(rows)

    agree = sum(r["match"] for r in rows)
    print(f"\nAgreement: {agree} of {len(rows)}")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
