# FastAPI Docs RAG

A question-answering assistant for FastAPI's documentation. It answers with citations to the exact sections it used, and refuses when the docs don't cover the question.

## What it does

[Two cited example answers and one refusal, copied from your `/ask` output.]

## Architecture

[Mermaid diagram: question → hybrid search (BM25 + dense, RRF) → cross-encoder reranker → threshold check → generator (gpt-oss-120b) → citation check → answer.]

## Results

### Retrieval ablation (dev set, 165 questions)

| Row | Config | hit@5 | hit@10 | MRR | p50 latency |
|---|---|---|---|---|---|
| 1 | BM25 only | 137 of 165 | 147 of 165 | 0.715 | 8 ms |
| 2 | Dense only | 144 of 165 | 152 of 165 | 0.704 | 56 ms |
| 3 | Hybrid (RRF) | 148 of 165 | 158 of 165 | 0.738 | 98 ms |
| 4 | Hybrid + reranker | 143 of 165 | 143 of 165 | 0.753 | 2583 ms |
| 5 | Hybrid + reranker, ~150-word chunks | 148 of 165 | 148 of 165 | 0.769 | 2268 ms |
| 6 | Hybrid + reranker, ~500-word chunks | 143 of 165 | 143 of 165 | 0.753 | 2646 ms |
| 7 | Hybrid + reranker, heading prefix off | 137 of 165 | 137 of 165 | 0.699 | 2620 ms |

Rows 4 to 7 keep only 5 results, so their hit@10 equals hit@5.

### Abstention and generation (dev set)

[PHASE 6 RESULT: the final report block from the rerun.]

### Limitations

- Dev results only. The held-out test run is [PHASE 7 STATUS].
- Small evaluation sets: 10 unanswerable questions and 30 hard questions. One miss moves a score by 10 points.
- The judge did not agree with hand labels often enough to use (4 of 10). Answer quality is reported from the live run and hand checks.
- The corpus is one FastAPI version. Answers do not update when the docs change.
- Dependence on a free hosted model with rate limits, which caused repeated retries during evaluation.
- Not compared against a frontier model on the same questions.

## Key decisions

See `docs/decisions.md`. The important ones: the child-section scoring rule (decision 7) and the 0.5 abstention threshold (decision 8).

## Reproduce

[Exact commands for ingest, evaluation, and running the API, added in Phase 9.]

### Held-out test (175 questions, run once)

held-out test: 175 of 175 scored, 0 errors. False refusals: 8 of 165 answerable. Correct refusals: 10 of 10 unanswerable. Citation status and refusal source are known for 56 of 175 records; the other 119 were recovered from run logs, which recorded refusal and errors but not those fields.
