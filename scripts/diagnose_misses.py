# For each retrieval miss, find the gold section's rank in the hybrid top 50.
# Rank 21-50: widening the reranker candidate pool could fix it.
# None: the hybrid search never retrieves it; a bigger change is needed.

from src.retrieval import hybrid_search, CHUNKS_PATH, load_chunks
from scripts.run_baseline import dev_questions
from scripts.failure_taxonomy import is_gold

MISSES = ["syn-066", "syn-096", "syn-119", "syn-137", "hard-001", "hard-002", "hard-029"]

section_of = {c["chunk_id"]: c["section_key"] for c in load_chunks(CHUNKS_PATH)}
rows = {r["id"]: r for group in dev_questions().values() for r in group}

for qid in MISSES:
    r = rows[qid]
    gold = set(r.get("gold") or [])
    ranked = hybrid_search(r["question"], 50)
    rank = next((i + 1 for i, c in enumerate(ranked) if is_gold(section_of[c], gold)), None)
    print(f"{qid:10} gold rank in hybrid top 50 = {rank}")
