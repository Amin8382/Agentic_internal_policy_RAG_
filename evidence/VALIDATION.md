# Verified starter validation

Run date: 5 November 2026. Python 3.12.14 on Linux. These are actual checks run while preparing this starter. Windows PowerShell instructions are provided but were not executed on Windows.

## Automated and interface checks

- `python -m pytest -q`: **12 passed**, including version exclusion, duplicate-active-version rejection, document removal on rebuild, evaluation-label integrity, citation-ID rejection, empty-evidence abstention, LangChain chain plumbing, Qdrant wiring and real MCP calls over stdio.
- A real HTTP MCP server/client session listed and invoked both tools successfully.
- Streamlit `AppTest` loaded `app.py`, selected BM25, submitted a question through the HTTP MCP client and displayed four retrieved evidence passages with no application exception/error.
- `pip check`: no broken installed requirements.
- Text-PDF ingestion was exercised with the supplied two-page project brief in an isolated temporary corpus: five chunks retained correct 1-based page citations. The brief is not part of the demo policy corpus.
- The Qdrant regression test uses deterministic fake embeddings only to test integration. The semantic benchmark below used the actual downloaded MiniLM weights. These are different checks.

## Retrieval results

Source: `test_bm25-dense-hybrid_retrieval.json` and its per-question JSONL file.
40 test questions were run. Recall and MRR below average the **36 policy-answerable test questions**. Four test questions lacking the requested answer/capability are reserved for abstention evaluation.

| Retriever | Recall@1 | Recall@3 | MRR@3 | Mean query time (ms) |
|---|---:|---:|---:|---:|
| BM25 | 0.9028 | 1.0000 | 0.9537 | 0.115 |
| MiniLM + Qdrant | 0.9306 | 1.0000 | 0.9722 | 21.686 |
| RRF hybrid | 0.9583 | 1.0000 | 0.9861 | 15.564 |

All three found every required gold section within the first three chunks on this tiny authored dataset. Hybrid's higher first-result performance is an observation on these questions, not evidence of universal superiority. The lower measured hybrid latency is affected by sequential execution and warm caches; do not interpret it as a speed advantage over dense retrieval.

Metadata includes source hashes, question-set hash, timestamp and model name. Full Recall@4/5 and MRR@1/4/5 values are in the JSON. The separately recorded BM25-only run is retained as earlier measurement evidence.

## Still unverified

There was no configured Groq API key in the execution environment. **Live generated answers, model-selected structured output, generation accuracy, semantic citation support and refusal behavior were not evaluated against a live LLM.** The tests use a stub to verify the chain connection and validate mechanical source IDs. The updated starter adds RAGAS; see `RAGAS_VALIDATION.md`. Run `evaluate.py --methods dense --split test --ragas`, then inspect the scores and complete the human review before presenting generation results.

No fine-tuning experiment, independent annotation review, real-company evaluation, production access control, Windows execution, deployment or GitHub publication has been completed. The report and demo documents are preparation materials.

The synthetic documents and questions were authored together; even the fixed test split is not an independently collected benchmark. No model training occurred, and the retrieval implementation was not retuned against these test results. A later evaluation should include independently authored scenarios and real policy documents when authorized.
