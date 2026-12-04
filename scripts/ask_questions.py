# Send hand-written questions to /ask and save the answers for grading.

import json
import time
from pathlib import Path

import requests

API = "http://127.0.0.1:8000/ask"
OUTPUT = Path("results/phase2_answers.json")

QUESTIONS = [
    "How do I declare an optional query parameter with a default of None?",
    "How do I validate the type of a path parameter?",
    "What is response_model used for?",
    "How does dependency injection work with Depends?",
    "How do I run a task in the background after sending the response?",
    "How do I upload a file?",
    "How do I enable CORS in my app?",
    "How do I add JWT authentication with OAuth2?",
    "How do I receive a Pydantic model as a request body?",
    "How do I run code on application startup and shutdown?",
]


def main():
    rows = []
    for question in QUESTIONS:
        response = requests.post(API, json={"question": question}, timeout=60)
        data = response.json() if response.ok else {"error": response.status_code}
        rows.append({"question": question, **data})

        status = "REFUSED" if data.get("refused") else "ANSWER"
        cites = len(data.get("citations", []))
        print(f"{status:8} cites={cites} failed={data.get('citations_failed')} | {question}")

        # Stay under Groq's free limit of 30 requests per minute.
        time.sleep(30)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved {len(rows)} answers to {OUTPUT}")


if __name__ == "__main__":
    main()
