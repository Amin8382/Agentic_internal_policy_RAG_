# RAGAS integration validation

Updated 5 November 2026. The original retrieval benchmark in this folder remains valid and is not a RAGAS quality score.

## Implemented

- RAGAS 0.4.3 modern collections metrics: faithfulness, answer relevancy, context precision and context recall.
- `evaluate.py --ragas` generates real responses before scoring, keeping the exact top-four context passages and the full answer plus next step.
- Groq judge through its documented OpenAI-compatible endpoint, using `GROQ_API_KEY`. No request is configured to go to the OpenAI service.
- Local MiniLM embeddings for relevancy; independently configurable judge model.
- CSV/JSON/JSONL outputs with per-question scores, per-retriever means, counts of scored/error/skipped cases, and breakdowns by expected answer/clarification/escalation.
- Separate unanswerable-case escalation checks; exact Recall@k and MRR retained.

## Checks

The updated suite has **21 passing tests**. New checks cover reference-answer separation, full response and context preservation, missing-policy exclusions, generation failures, non-finite scores, judge errors, actual RAGAS metric execution with a scripted judge, output exports, and the SDK adapter against mocked HTTP.

The adapter test uses the actual OpenAI-compatible SDK and RAGAS factory, verifies that the configured request targets `api.groq.com`, and parses a mocked structured response. It makes no live API call. Scripted verdicts and embeddings are test fixtures, not measured application quality, and their scores are not exported as benchmark evidence.

The actual RAGAS HuggingFace embedding adapter was also initialized with the downloaded MiniLM model and returned a 384-dimensional vector. A fresh environment installed `requirements-ragas.txt` and `requirements-dev.txt`; `pip check` reported no broken requirements. Exact key versions are in `ragas_tested_versions.json`.

## Pending live evaluation

No Groq key was configured, so **no live RAGAS quality scores or judge conclusions are claimed**. Add the key to `.env` locally, then run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ragas.txt
.\.venv\Scripts\python.exe evaluate.py --methods dense --split dev --ragas
.\.venv\Scripts\python.exe evaluate.py --methods dense --split test --ragas
```

Inspect scored/error/skipped counts, compare expected-status groups, and manually review source support before including scores in the technical report. The default judge and generator share a model family; report that limitation or choose another compatible Groq judge with `RAGAS_JUDGE_MODEL`.
