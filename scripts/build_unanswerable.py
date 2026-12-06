# Build data/eval/unanswerable.jsonl: questions the FastAPI docs do not answer.
# The correct system behavior for every item is refusal.

import json
from pathlib import Path

OUTPUT = Path("data/eval/unanswerable.jsonl")

QUESTIONS = [
    # Other frameworks
    "How do I use Ruby on Rails models with FastAPI routes?",
    "How do I use Prisma as the ORM in a FastAPI project?",
    "How do I use gRPC services alongside FastAPI endpoints?",
    "How do I run Celery beat periodic schedules from FastAPI?",
    "How do I use Pony ORM with FastAPI?",
    "How do I use Spring Boot security filters in FastAPI?",
    "How do I use Angular components inside FastAPI templates?",
    # Deployment platforms
    "How do I deploy FastAPI to Google Cloud Run?",
    "How do I deploy FastAPI on DigitalOcean App Platform?",
    "How do I deploy FastAPI on Vercel?",
    "How do I deploy FastAPI to Azure App Service with a custom domain?",
    "How do I deploy FastAPI on Heroku with a Procfile?",
    "How do I deploy FastAPI to Google Cloud Functions?",
    "How do I deploy FastAPI on Netlify?",
    # Behavior FastAPI does not have
    "Does FastAPI cache responses automatically?",
    "Does FastAPI have built-in per-user rate limiting?",
    "Does FastAPI generate a CRUD admin panel automatically?",
    "Does FastAPI include a built-in admin dashboard?",
    "Does FastAPI run database migrations automatically?",
    "Does FastAPI come with a built-in user registration form?",
]


def main():
    assert len(QUESTIONS) == 20, f"expected 20 questions, got {len(QUESTIONS)}"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8") as f:
        for index, question in enumerate(QUESTIONS, start=1):
            row = {
                "id": f"unans-{index:03d}",
                "question": question,
                "expected": "refuse",
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Wrote {len(QUESTIONS)} questions to {OUTPUT}")


if __name__ == "__main__":
    main()
