# FastAPI endpoint: POST /ask returns a cited answer; GET /health reports status.
import time

import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from pydantic import BaseModel, Field

from src.generate import answer_question
from src.retrieval import CHUNKS_PATH, hybrid_search, load_chunks, rerank_scored


app = FastAPI(title="FastAPI docs RAG")

def client_ip(request: Request) -> str:
    # Behind the Cloudflare tunnel, requests arrive from 127.0.0.1,
    # so use the address Cloudflare reports for the real visitor.
    return request.headers.get("cf-connecting-ip") or get_remote_address(request)


limiter = Limiter(key_func=client_ip)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limited(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "Too many questions from your address. Please wait a minute and try again."},
    )

# Load chunks once at startup, keyed by ID for fast lookup.
CHUNKS = {chunk["chunk_id"]: chunk for chunk in load_chunks(CHUNKS_PATH)}
TOP_K = 8

THRESHOLD = 0.5  # chosen on dev; see docs/decisions.md, decision 8


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@app.get("/health")
def health():
    return {"status": "ok", "chunks_loaded": len(CHUNKS)}


@app.post("/ask")
@limiter.limit("5/minute;40/hour")
def ask(request: Request, body: AskRequest):
    start = time.perf_counter()
    scored = rerank_scored(body.question, hybrid_search(body.question, 20))
    top_score = scored[0][1]

    if top_score < THRESHOLD:
        return {
            "answer": "I couldn't find this in the FastAPI docs.",
            "refused": True,
            "citations": [],
            "citations_failed": False,
            "top_score": round(top_score, 3),
            "latency_ms": round((time.perf_counter() - start) * 1000, 1),
            "refusal_source": "threshold",
        }

    chunks = [CHUNKS[chunk_id] for chunk_id, _ in scored[:TOP_K]]
    try:
        result = answer_question(body.question, chunks)
    except (requests.RequestException, RuntimeError):
        raise HTTPException(
            status_code=503,
            detail="The answer service is unavailable. Try again shortly.",
        )

    result.setdefault("refusal_source", None)
    result["top_score"] = round(top_score, 3)
    result["latency_ms"] = round((time.perf_counter() - start) * 1000, 1)
    return result
