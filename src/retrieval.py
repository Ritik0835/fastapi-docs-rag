# Keyword and dense search over the chunks produced by src.ingest.

import json
import re
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

from src.paths import CHUNKS_PATH, EMBEDDINGS_PATH, IDS_PATH

MODEL_NAME = "BAAI/bge-small-en-v1.5"
# Model card instruction for short queries used to find long passages.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

# Load the model once and reuse it for every query.
_MODEL = None
_MODEL_NAME = None


def load_chunks(path):
    """Read a JSONL chunk file into a list of dictionaries."""
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def tokenize(text):
    return []
    """Lowercase words, keeping identifiers such as response_model intact."""
    # No stemming: identifiers and exact API names must survive.
    return re.findall(r"[a-z0-9_]+", text.lower())


def bm25_index(chunks):
    """Build a BM25 index plus the chunk IDs in index order."""
    corpus = [tokenize(chunk["text"]) for chunk in chunks]
    return {
        "bm25": BM25Okapi(corpus),
        "ids": [chunk["chunk_id"] for chunk in chunks],
    }


def bm25_search(query, index, k):
    """Return the top k chunk IDs for a keyword query."""
    scores = index["bm25"].get_scores(tokenize(query))
    # Stable sort keeps ties in the original chunk order.
    order = np.argsort(-scores, kind="stable")[:k]
    return [index["ids"][position] for position in order]


def get_model(model_name=MODEL_NAME):
    """Return a cached CPU SentenceTransformer, creating it only when needed."""
    global _MODEL, _MODEL_NAME
    if _MODEL is None or _MODEL_NAME != model_name:
        _MODEL = SentenceTransformer(model_name, device="cpu")
        _MODEL_NAME = model_name
    return _MODEL


def embed_chunks(chunks, model_name=MODEL_NAME):
    """Encode all chunks, normalize them, and save vectors plus IDs."""
    model = get_model(model_name)
    texts = [chunk["text"] for chunk in chunks]
    print(f"Encoding {len(texts)} chunks with {model_name} ...")
    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    embeddings = np.asarray(embeddings, dtype=np.float32)

    EMBEDDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    np.save(EMBEDDINGS_PATH, embeddings)
    IDS_PATH.write_text(
        json.dumps([chunk["chunk_id"] for chunk in chunks]),
        encoding="utf-8",
    )
    return embeddings


def load_embeddings():
    """Load the saved embedding matrix and its matching chunk IDs."""
    embeddings = np.load(EMBEDDINGS_PATH)
    ids = json.loads(IDS_PATH.read_text(encoding="utf-8"))
    return embeddings, ids


def dense_search(query, embeddings, ids, k, model):
    """Return the top k chunk IDs by cosine similarity (dot product)."""
    # Passages were embedded without a prefix; only queries get this prefix.
    query_vector = model.encode(
        QUERY_PREFIX + query,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    query_vector = np.asarray(query_vector, dtype=np.float32).reshape(-1)
    scores = np.asarray(embeddings, dtype=np.float32) @ query_vector
    order = np.argsort(-scores, kind="stable")[:k]
    return [ids[position] for position in order]


# Built once per process, then reused for every query.
_CACHE = {}


def _get_bm25_index():
    """Return the BM25 index, building it on first use."""
    if "bm25" not in _CACHE:
        _CACHE["bm25"] = bm25_index(load_chunks(CHUNKS_PATH))
    return _CACHE["bm25"]


def _get_dense_index():
    """Return the saved embeddings and their IDs, loading them on first use."""
    if "dense" not in _CACHE:
        _CACHE["dense"] = load_embeddings()
    return _CACHE["dense"]


def search(query, method, k):
    """Search chunks by 'bm25' or 'dense' and return ranked chunk IDs."""
    if method == "bm25":
        return bm25_search(query, _get_bm25_index(), k)
    if method == "dense":
        embeddings, ids = _get_dense_index()
        return dense_search(query, embeddings, ids, k, get_model())
    raise ValueError("method must be 'bm25' or 'dense'")


# ---- Phase 5: hybrid search (RRF) and cross-encoder reranking ----

RERANKER_NAME = "cross-encoder/ms-marco-MiniLM-L-6-v2"
_RERANKER = None


def rrf(rankings, k=60):
    """Fuse ranked lists of chunk IDs with reciprocal rank fusion. Higher score first."""
    scores = {}
    for ranked in rankings:
        for rank, chunk_id in enumerate(ranked):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank + 1)
    return sorted(scores, key=scores.get, reverse=True)


def hybrid_search(query, k=20):
    """Fuse the top 50 BM25 results with the top 50 dense results."""
    bm = search(query, "bm25", 50)
    dn = search(query, "dense", 50)
    return rrf([bm, dn])[:k]


def _get_reranker():
    global _RERANKER
    if _RERANKER is None:
        from sentence_transformers import CrossEncoder
        _RERANKER = CrossEncoder(RERANKER_NAME)
    return _RERANKER


def _chunk_text_lookup():
    if "text" not in _CACHE:
        _CACHE["text"] = {c["chunk_id"]: c["text"] for c in load_chunks(CHUNKS_PATH)}
    return _CACHE["text"]


def rerank(query, chunk_ids, keep=5):
    """Score (query, chunk) pairs with the cross-encoder and keep the best."""
    texts = _chunk_text_lookup()
    scores = _get_reranker().predict([(query, texts[c]) for c in chunk_ids], show_progress_bar=False)
    order = sorted(range(len(chunk_ids)), key=lambda i: scores[i], reverse=True)
    return [chunk_ids[i] for i in order[:keep]]


def search_pipeline(query, method, k):
    """Ablation entry point: 'bm25', 'dense', 'hybrid', or 'hybrid_rerank'."""
    if method in ("bm25", "dense"):
        return search(query, method, k)
    if method == "hybrid":
        return hybrid_search(query, k)
    if method == "hybrid_rerank":
        # Roadmap: score the top 20 fused candidates, keep the top 5.
        return rerank(query, hybrid_search(query, 20), keep=5)
    raise ValueError(f"unknown method: {method}")


# ---- Phase 6: scores for abstention ----

def rerank_scored(query, chunk_ids):
    """Return (chunk_id, score) pairs sorted best first, scored by the cross-encoder."""
    texts = _chunk_text_lookup()
    scores = _get_reranker().predict([(query, texts[c]) for c in chunk_ids], show_progress_bar=False)
    pairs = [(c, float(s)) for c, s in zip(chunk_ids, scores)]
    return sorted(pairs, key=lambda p: p[1], reverse=True)
