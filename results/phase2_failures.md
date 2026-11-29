# Phase 2 failures

## 1. Refusal not triggered (unanswerable question)

- Question: "Does FastAPI include a Django-style ORM?"
- Expected: refusal ("I couldn't find this in the FastAPI docs.")
- Got: an answer saying FastAPI has no Django-style ORM, citing release-notes.md (0.3.0), which only says SQLAlchemy is supported.
- Cause: no abstention yet. The pipeline always passes top-5 chunks to the model, so it always answers. The claim is only weakly supported by the cited passage.
- Fix planned: Phase 6, threshold on the top reranker score, plus a faithfulness check.




## 2. Refused: path parameter validation

- Question: "How do I validate the type of a path parameter?"
- Expected: an answer from the Path Parameters section.
- Got: refusal.
- Cause: likely a retrieval miss. The right section probably wasn't in the top 5 BM25 results. To confirm, we'll check hit@5 for this question in Phase 4.

## 3. Refused: Pydantic model as request body

- Question: "How do I receive a Pydantic model as a request body?"
- Expected: an answer from the Request Body section.
- Got: refusal.
- Cause: likely a retrieval miss. BM25 returned off-topic results for this query, while dense search found the right section. To confirm, we'll check hit@5 in Phase 4.

## Summary

- Answered: 8 of 10, all correct after manual check.
- Refused: 2 of 10, both wrong (docs cover both topics).
