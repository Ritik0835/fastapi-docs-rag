# Generate synthetic questions: one question per sampled chunk.
# The gold label is the chunk's section key, so the set survives re-chunking.

import argparse
import json
import os
import random
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

from src.retrieval import CHUNKS_PATH, load_chunks

load_dotenv()

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
OUTPUT = Path("data/eval/synthetic.jsonl")
MIN_WORDS = 80  # very short chunks often can't support a real question
PROMPT = """Here is a passage from the FastAPI documentation:

{text}

Write one question a developer might ask that this passage answers.
Phrase it in your own words and do not copy any sentence from the passage.
Reply with only the question, nothing else."""


def ask_model(prompt):
    """Call Groq at temperature 0.7 and wait out rate limits (HTTP 429)."""
    key = os.environ["GROQ_API_KEY"]
    for attempt in range(5):
        response = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": MODEL,
                "temperature": 0.7,
                "max_completion_tokens": 1024,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60,
        )
        if response.status_code == 429:
            print("  rate limited, waiting 60 seconds")
            time.sleep(60)
            continue
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()
    raise RuntimeError("still rate limited after 5 tries")


def clean_question(text):
    """Keep one line, drop quotes, reject empty or multi-question output."""
    question = text.splitlines()[0].strip().strip('"') if text.strip() else ""
    if not question or question.count("?") > 1 or len(question) > 300:
        return None
    return question


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=300)
    parser.add_argument("--pause", type=float, default=8.0)
    args = parser.parse_args()

    chunks = [
        c for c in load_chunks(CHUNKS_PATH)
        if c["word_count"] >= MIN_WORDS
        and not c["source_path"].startswith("release-notes")
    ]
    random.Random(42).shuffle(chunks)  # fixed seed: the same sample every run
    sample = chunks[: args.limit]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUTPUT.exists():
        done = {json.loads(line)["chunk_id"] for line in OUTPUT.read_text(encoding="utf-8").splitlines() if line.strip()}

    written = 0
    with OUTPUT.open("a", encoding="utf-8") as f:
        for chunk in sample:
            if chunk["chunk_id"] in done:
                continue
            raw = ask_model(PROMPT.format(text=chunk["text"]))
            question = clean_question(raw)
            if question is None:
                print(f"  skipped (bad output): {chunk['chunk_id']}")
                continue
            row = {
                "id": f"syn-{len(done) + written + 1:03d}",
                "question": question,
                "section_key": chunk["section_key"],
                "chunk_id": chunk["chunk_id"],
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            written += 1
            print(f"{row['id']} | {question}")
            time.sleep(args.pause)  # stay under the free-tier tokens-per-minute limit

    print(f"\nWrote {written} new questions to {OUTPUT}")


if __name__ == "__main__":
    main()

