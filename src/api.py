# FastAPI endpoint: POST /ask returns a cited answer; GET /health reports status.

import time

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.generate import answer_question
from src.retrieval import CHUNKS_PATH, load_chunks, search

app = FastAPI(title="FastAPI docs RAG")

# Load chunks once at startup, keyed by ID for fast lookup.
CHUNKS = {chunk["chunk_id"]: chunk for chunk in load_chunks(CHUNKS_PATH)}
TOP_K = 5


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)


@app.get("/health")
def health():
    return {"status": "ok", "chunks_loaded": len(CHUNKS)}


@app.post("/ask")
def ask(request: AskRequest):
    start = time.perf_counter()
    chunk_ids = search(request.question, "bm25", TOP_K)
    chunks = [CHUNKS[chunk_id] for chunk_id in chunk_ids]

    try:
        result = answer_question(request.question, chunks)
    except (requests.RequestException, RuntimeError):
        raise HTTPException(
            status_code=503,
            detail="The answer service is unavailable. Try again shortly.",
        )

    result["latency_ms"] = round((time.perf_counter() - start) * 1000, 1)
    return result
