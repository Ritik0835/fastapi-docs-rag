# Phase 2 failures

## 1. Refusal not triggered (unanswerable question)

- Question: "Does FastAPI include a Django-style ORM?"
- Expected: refusal ("I couldn't find this in the FastAPI docs.")
- Got: an answer saying FastAPI has no Django-style ORM, citing release-notes.md (0.3.0), which only says SQLAlchemy is supported.
- Cause: no abstention yet. The pipeline always passes top-5 chunks to the model, so it always answers. The claim is only weakly supported by the cited passage.
- Fix planned: Phase 6, threshold on the top reranker score, plus a faithfulness check.
