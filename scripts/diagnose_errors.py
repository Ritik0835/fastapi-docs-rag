# Show the real exception behind the 503 for the failing dev questions.

from src.api import AskRequest, ask

QUESTIONS = {
    "hard-027": "[0.118.0] Use case for early closing in yield dependencies (session commit before response)",
    "unans-012": "How do I deploy FastAPI on Heroku with a Procfile?",
    "unans-014": "How do I deploy FastAPI on Netlify?",
    "unans-019": "Does FastAPI run database migrations automatically?",
}

for qid, question in QUESTIONS.items():
    try:
        out = ask(AskRequest(question=question))
        print(qid, "OK refused=", out["refused"], "source=", out.get("refusal_source"))
    except Exception as exc:
        cause = exc.__context__
        print(qid, "FAILED:", type(exc).__name__, "| cause:", type(cause).__name__, "|", str(cause)[:300])

