# FastAPI Docs Assistant

**Ask a question about FastAPI and get an answer that points to the exact part of the official docs it came from. If the docs don't cover your question, it says so instead of guessing.**

**Live demo:** http://3.80.73.134:8000/docs

To try it: open the link, click `POST /ask`, click **Try it out**, type a question, and click **Execute**.

- **Limit:** 5 questions per minute and 40 per hour for each visitor.
- **First question is slow:** it takes 1 to 2 minutes after the server starts, while the search models load. Later questions take a few seconds.
- **The address can change** if the server is stopped and started again.

---

## What it does, in plain words

Think of a librarian who has read only the FastAPI manual. You ask a question. The librarian finds the right pages, reads them, answers in a few sentences, and tells you which pages were used. If the manual doesn't cover your question, the librarian says so.

## Examples (real output from the live system)

**Question:** How do I declare an optional query parameter with a default of `None`?

**Answer:** Declare the parameter and give it a default value of `None`. For example, `def read_items(q: str | None = None)`. Setting the default to `None` makes the query parameter optional; if the client omits it, FastAPI receives `None`.

**Cited sections:** Query Parameters > Optional parameters; Query Parameters > Required query parameters; Query Parameters and String Validations > Required parameters > Required parameters and `None`

**Question:** Does FastAPI run database migrations automatically?

**Answer:** I couldn't find this in the FastAPI docs.

---

## How it works

1. The FastAPI documentation (159 pages) is cut into about 2,000 small sections. Each section keeps its title.
2. When you ask a question, the system searches the sections two ways: by matching exact words, and by matching meaning. It combines both lists.
3. A second model re-scores the 20 best sections and keeps the strongest.
4. If even the best section is a weak match, the system refuses.
5. Otherwise, the top 8 sections go to a language model (`gpt-oss-120b`, through Groq). It is told to answer only from those sections and to cite them by number.
6. The system checks that every citation number points to a real section.

```mermaid
graph LR
    Q[Your question] --> S[Search by words + by meaning]
    S --> R[Re-score top 20]
    R --> T{Strong enough match?}
    T -- No --> F["I couldn't find this in the docs"]
    T -- Yes --> G[Language model answers from top 8 sections]
    G --> C[Check citations]
    C --> A[Answer with section citations]
```

---

## Results

Every number below was measured, and the saved results are in `results/`.

- **Dev questions** were used to make design choices.
- **Test questions** were held back. They were not used for any choice, and each was asked once.

### Which search method finds the right section best

Dev set, 165 questions.

- **Correct section in top 5:** how often the right section appeared among the first five results.
- **Ranking score (MRR):** 1.0 means the right section was always first. Higher is better.
- **Speed:** the median time to answer a search.

| Row | Method | Correct section in top 5 | In top 10 | Ranking score | Speed |
|---|---|---|---|---|---|
| 1 | Keyword search only (BM25) | 137 of 165 | 147 of 165 | 0.715 | 8 ms |
| 2 | Meaning search only (dense) | 144 of 165 | 152 of 165 | 0.704 | 56 ms |
| 3 | Both combined (hybrid) | 148 of 165 | 158 of 165 | 0.738 | 98 ms |
| 4 | Hybrid + re-scoring (**live system**) | 143 of 165 | 143 of 165 | 0.753 | 2.6 s |
| 5 | Row 4 with shorter sections (~150 words) | 148 of 165 | 148 of 165 | 0.769 | 2.3 s |
| 6 | Row 4 with longer sections (~500 words) | 143 of 165 | 143 of 165 | 0.753 | 2.6 s |
| 7 | Row 4 without section titles | 137 of 165 | 137 of 165 | 0.699 | 2.6 s |

Rows 4 to 7 keep only five results, so their top-10 count equals their top-5 count.

**What this shows:** combining the two search methods finds the right section more often than either one alone. Adding the re-scoring step improves ranking, but it's slow. Section titles matter: removing them drops the top-5 count from 143 to 137.

### Refusals and answers on the dev set

Dev set, 175 questions. The live system was run on all of them, with no errors.

| Check | Result |
|---|---|
| Answerable questions refused by mistake | 7 of 165 (6 by the threshold, 1 by the language model) |
| Unanswerable questions refused correctly | 10 of 10 (5 by the threshold, 5 by the language model) |
| Answers with a citation that failed validation | 3 of 158 answered questions |

### Held-out test (175 questions, run once)

| Check | Result |
|---|---|
| Questions scored | 175 of 175, with 0 errors |
| Answerable questions refused by mistake | 8 of 165 |
| Unanswerable questions refused correctly | 10 of 10 |
| Citation check, known records only | 1 failure among 56 records with complete data |

**How the test was run:** the free Groq daily limit interrupted the run several times, so it was finished across several sessions. A restart briefly overwrote the results file, and 119 results were recovered from saved logs. Those logs recorded whether each question was refused, but not the citation check or the source of the refusal. So the citation check covers 56 questions, and the refusal counts cover all 175.

---

## What the numbers mean

- **Finding the right section:** the system finds the right section for most questions, and combining two search methods works better than either alone.
- **Refusing:** it correctly refuses almost every unanswerable question it was tested on. But it also refuses about 1 in 20 answerable questions it should answer.
- **Refusals are not guaranteed.** In a live test, the system answered "Does FastAPI include a Django-style ORM?" instead of refusing. The answer then included claims that the cited sections did not support. A refusal happens when the search score is low or the language model decides to refuse, and the second check is not reliable.
- **Citations are checked for format, not truth.** The system confirms each citation number points to a real section. It doesn't confirm that the section supports every sentence.

## Limitations

- **Small test sets.** There are only 10 unanswerable questions, so one miss changes that result by 10 percentage points.
- **Answers are not scored automatically.** An automatic judge agreed with human grades on only 4 of 10 items, so it wasn't used. Answer quality rests on manual checks.
- **One version of the docs.** Answers reflect the FastAPI docs as they were when the index was built. They won't update when FastAPI changes.
- **Depends on a free hosted model** with daily usage limits, which slowed down the evaluation.
- **Not compared with other assistants.** It hasn't been tested against ChatGPT or Claude on the same questions.
- **Simple hosting.** The live server runs on a single small machine, with no backup or load balancing.

## Key decisions

The full reasoning is in [`docs/decisions.md`](docs/decisions.md). The most important ones are:

- **Decision 10:** a section counts as a hit if it is the right section or a subsection of it.
- **Decision 11:** the refusal threshold is 0.5, chosen on dev questions only.
- **Decision 14:** the language model receives the top 8 sections, chosen on dev questions only.

## Run it yourself

You need Docker (or Python 3.14) and a free Groq API key from console.groq.com.

**1. Get the code and add your key**

```bash
git clone https://github.com/Ritik0835/fastapi-docs-rag.git
cd fastapi-docs-rag
echo "GROQ_API_KEY=your_key_here" > .env
```

Keep `.env` private. It's listed in `.gitignore`, so it won't be committed.

**2. Run with Docker**

```bash
docker build -t fastapi-docs-rag .
docker run --rm -p 8000:8000 --env-file .env fastapi-docs-rag
```

Open http://localhost:8000/docs in your browser.

**Or run with Python**

```bash
pip install -r requirements.txt
uvicorn src.api:app --reload
```

**3. Reproduce the measurements (optional)**

```bash
python -m src.ingest                      # rebuild the sections from the docs
python -m scripts.run_baseline            # search method comparison
python -m scripts.run_ablation            # ablation rows 1 to 4
python -m scripts.sweep_threshold         # refusal threshold sweep
```

The scripts that call Groq (`scripts.dev_eval_phase6` and `scripts.test_run`) use the free daily limit, so they can take several days to finish for the full test set.

## Project layout

- `src/`: the system (search, re-scoring, answering, API)
- `scripts/`: the experiments and evaluations
- `data/`: the docs, the search index, and the question sets (`data/eval/split.json` marks which questions are dev and which are test)
- `results/`: every measurement, saved as files
- `docs/decisions.md`: why each choice was made

## What I'd do next

- Compare the system with a frontier model on the same test questions.
- Hand-score more answers, so answer quality can be measured.
- Rebuild the index automatically when FastAPI releases a new version.
- Add a check that fails the build if search quality drops.

## Credits

Built with FastAPI, rank-bm25, sentence-transformers (BGE embeddings and a MiniLM reranker), and the Groq API. The FastAPI documentation belongs to its authors. This project uses it only for research and learning.
