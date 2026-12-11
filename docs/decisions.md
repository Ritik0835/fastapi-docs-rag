# Decision log

## 1. Corpus

- Decision: Use the English FastAPI documentation from `https://github.com/fastapi/fastapi`, folder `docs/en/docs`, copied unchanged to `data/raw/`. Source commit: `05e6df7e906c3decba377c37548019973f40bf15`.
- Alternatives rejected: Translated docs folders (`docs/de/docs`, `docs/es/docs`, etc.), scraping the live website, and using API reference only.
- Reason: The user asked for English docs; the Markdown source is stable, versioned, and easy to cite by file path.
- Date: 2026-11-19

## 2. Keyword search

- Decision: Use `rank-bm25` for lexical/BM25 retrieval.
- Alternatives rejected: Elasticsearch/OpenSearch (extra server), Whoosh (another index to maintain), and a hand-written TF-IDF scorer (more code for no clear gain).
- Reason: `rank-bm25` is small, pure Python, CPU-friendly, and works well on a small corpus.
- Date: 2026-11-19

## 3. Embeddings

- Decision: Use `BAAI/bge-small-en-v1.5` for dense embeddings. The query prefix was checked on the model card at `https://huggingface.co/BAAI/bge-small-en-v1.5`: the card lists `Represent this sentence for searching relevant passages: ` as the query instruction for retrieval, adds it to queries for short-query-to-long-passage search, and says passages get no instruction. Phase 1 must confirm the prefix choice when the model is actually used.
- Alternatives rejected: `sentence-transformers/all-MiniLM-L6-v2` (lower retrieval score on the card), `BAAI/bge-base-en-v1.5` and `BAAI/bge-large-en-v1.5` (larger and slower on CPU), and hosted embedding APIs (extra cost and a key).
- Reason: Small English model with strong benchmark results and 384-dimensional vectors, which keeps CPU indexing cheap. No model weights were downloaded in Phase 0.
- Date: 2026-11-19

## 4. Reranker

- Decision: Use `cross-encoder/ms-marco-MiniLM-L-6-v2` to rerank candidates.
- Alternatives rejected: `BAAI/bge-reranker-base` (heavier on CPU), reranking with the embedding model, and no reranking stage.
- Reason: Small cross-encoder that can rescore a short candidate list on CPU without a GPU. No model weights were downloaded in Phase 0.
- Date: 2026-11-19

## 5. Vector store

- Decision: Keep dense vectors in a NumPy array saved to disk.
- Alternatives rejected: A vector database server (for example Qdrant or Milvus), because the corpus is small; a SQLite extension, because it adds setup without a benefit here.
- Reason: A single `.npy` file is simple, fast enough for this corpus, easy to inspect, and needs no extra service.
- Date: 2026-11-19

## 6. Generator

- Decision: Use Groq's API with `openai/gpt-oss-120b` as the answer generator, at temperature 0.
- Alternatives rejected: `llama-3.3-70b-versatile` (shut down on August 16, 2026, per Groq's deprecation page), and paid providers (the roadmap requires a free tier).
- Reason: Groq's free tier needs no card and allows 30 requests per minute. Groq's deprecation page lists this model as the recommended replacement.
- Judge: still open. It will use a different provider from the generator, chosen in Phase 3.
- Date: 2026-11-28

## 7. Experiment tracking

- Decision: Use MLflow to log retrieval ablation runs.
- Alternatives rejected: Hand-written CSV/JSON logs (no comparison UI), Weights & Biases (external account and network dependency).
- Reason: MLflow runs locally, records parameters and metrics, and is already installed for this project.
- Date: 2026-11-19

## 8. Deployment

- Decision: Deploy on Render using Docker.
- Alternatives rejected: Serverless platforms such as Vercel (less suitable for a long-running Python service), and a manually managed VM (more ops work).
- Reason: Render can build and run a Docker image directly, which keeps deployment reproducible and matches the Docker image planned for Phase 8.
- Date: 2026-11-19

## 9. BGE query prefix confirmed for Phase 1

- Decision: Prefix dense queries with `Represent this sentence for searching relevant passages: ` and do not prefix passages. Checked the model card again at `https://huggingface.co/BAAI/bge-small-en-v1.5/raw/main/README.md` on 2026-11-19.
- Alternatives rejected: No prefix at all. The card says v1.5 improves retrieval without an instruction and that skipping it causes only a slight degradation, but it still recommends the instruction for short-query-to-long-document retrieval, which is our case.
- Reason: Follow the model card's explicit retrieval instruction; document chunks stay unprefixed as required. The prefix is kept in one named constant so it can be changed in an ablation.
- Date: 2026-11-19


## 10. Scoring: parent and child sections count as hits

- Decision: a retrieved section is a hit if its key equals a gold key, or starts with the gold key followed by " > ". A child section of the gold section counts as a hit.
- Reason: section keys are nested, so an answer can sit one level below the section the gold label names (for example, "Download the files" under "Self-hosting JavaScript and CSS"). Exact matching would count these as misses for both methods, unevenly.
- Earlier numbers: the exact-match baseline (BM25 134/165, dense 143/165 hit@5) is kept in results/baseline_exact_match.json and recorded as superseded, not deleted.
- Date: 2026-12-06



## 11. Abstention threshold: 0.5 on the top cross-encoder score

- Decision: refuse when the top reranker score over the hybrid candidates is below 0.5.
- Chosen on dev only: 5 of 10 unanswerable questions refused, 6 of 165 answerable questions refused by mistake.
- Alternatives: 0.0 (3 of 10, 5 of 165) gives up two correct refusals for one fewer mistake. 1.0 (5 of 10, 8 of 165) is dominated by 0.5. 3.0 (7 of 10, 21 of 165) costs 15 mistakes for one more correct refusal.
- Limits: the dev set has only 10 unanswerable questions, and the scores of answerable and unanswerable questions overlap. The threshold is an approximation, not a clean boundary.
- Test set untouched: the unanswerable test questions are not used here and are reserved for the Phase 7 final run.
- Date: 2026-12-06


## 12. Phase 6 dev evaluation: results and interpretation

- Run: live /ask endpoint, threshold 0.5 plus generator refusal, 175 dev questions, 0 upstream errors at completion. Records came from several retries; errors were rate limits (HTTP 429), not model failures.
- Answerable (165): 11 false refusals (6 by threshold, 5 by generator).
- Unanswerable (10): 9 correct refusals (5 by threshold, 4 by generator), 1 missed.
- Citation failures among answered: 3 of 155 at the first run. On rerun, two of three passed; one (syn-253) was correct but cited nothing, and the docs do not state the return type, so it is unsupported.
- Variance: unans-019 flipped between runs (answered once, refused once), and the rerun of syn-092 and syn-234 passed their citation checks. Temperature 0 does not guarantee identical output across calls.
- Interpretation: the threshold alone catches about half of unanswerable questions. The generator's own refusal catches part of the rest, but it also refuses about 5 answerable questions the docs cover. Refusal behavior depends on both checks.
- Limits: 10 unanswerable dev questions, so one miss is 10 points. Runs are not a single clean pass.
- Test set: untouched; reserved for the Phase 7 final run.
- Date: 2026-12-06


## 13. Judge calibration: not adopted

- Judge: qwen/qwen3.8-27b, different family from the generator (gpt-oss-120b).
- Result: 4 of 10 agreement with hand labels (small sample).
- Causes: the judge answered "Partly" on 4 refusal items, which the rubric does not allow; it marked one refusal (hard-029) Correct where the hand label was Wrong; it marked one answer (hard-009) Partly where claim checks found all claims supported.
- Decision: the judge is not used to grade results. Answer quality is reported from the Phase 6 live run and hand checks.
- Hand labels were fixed before the judge ran and were not changed afterward.
- Date: 2026-12-06



## 14. Generator context: top 8 passages instead of top 5

- Decision: pass the top 8 reranked passages to the generator (`TOP_K = 8` in `src/api.py`).
- Reason: failure analysis showed most false refusals came from the gold section ranking 6th to 8th after the reranker. Those sections never reached the generator at top 5.
- Result on dev (165 answerable, 10 unanswerable):
  - Top 5: 11 false refusals, 9 of 10 correct refusals, 3 citation failures.
  - Top 8: 7 false refusals, 10 of 10 correct refusals, 3 citation failures.
- Cost: more tokens per question, so each answer uses more of the free-tier budget.
- Test set: not used for this decision.
- Date: 2026-12-07
