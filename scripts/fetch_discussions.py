# List answered Q&A discussions from the FastAPI repo, filtered to how-to topics.
# Data comes straight from GitHub's API, so every number and URL is real.

import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.environ["GITHUB_TOKEN"]
OUTPUT = Path("results/discussion_candidates.json")
SINCE = "2024-01-01"

# Keep titles that mention a docs topic.
TOPICS = [
    "background", "depend", "response", "middleware", "router", "lifespan",
    "query", "body", "test", "setting", "startup", "stream", "file", "upload",
    "cors", "websocket", "openapi", "exception", "route", "mount", "oauth",
    "security", "pydantic", "model", "path", "validation", "event",
]
# Drop titles that suggest support, install, or deployment problems.
SKIP = [
    "not working", "error", "install", "deploy", "docker", "cannot", "can't",
    "doesn't work", "crash", "bug", "release", "version",
]

QUERY = """
query($cursor: String) {
  repository(owner: "fastapi", name: "fastapi") {
    discussions(first: 100, after: $cursor, orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes { number title url createdAt isAnswered category { name } }
    }
  }
}
"""


def graphql(cursor):
    response = requests.post(
        "https://api.github.com/graphql",
        headers={"Authorization": f"Bearer {TOKEN}"},
        json={"query": QUERY, "variables": {"cursor": cursor}},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["data"]["repository"]["discussions"]


def wanted(title):
    lower = title.lower()
    return any(t in lower for t in TOPICS) and not any(s in lower for s in SKIP)


def main():
    rows, cursor, done = [], None, False
    while not done:
        data = graphql(cursor)
        for node in data["nodes"]:
            date = node["createdAt"][:10]
            if date < SINCE:
                done = True
                break
            if node["isAnswered"] and node["category"]["name"] == "Questions" and wanted(node["title"]):
                rows.append({
                    "number": node["number"],
                    "url": node["url"],
                    "date": date,
                    "question": node["title"],
                })
        if not data["pageInfo"]["hasNextPage"]:
            break
        cursor = data["pageInfo"]["endCursor"]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{len(rows)} candidates written to {OUTPUT}")


if __name__ == "__main__":
    main()
