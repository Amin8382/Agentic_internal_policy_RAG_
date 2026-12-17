# Windows-ready package validation

Prepared 19 November 2026 from the recovered PolicyDesk starter. The original evidence files dated 5 November are retained unchanged. This record describes the new checks; it does not claim execution on the user's Windows PC.

## Changes in this package

- Numbered Windows setup, start and evaluation launchers, with a short `START_HERE.txt` guide.
- Setup preserves existing `.env` and `.venv`, uses an isolated environment and installs CPU PyTorch for a fresh installation. An existing PyTorch build is retained subject to compatible dependency constraints.
- A single launcher starts MCP and Streamlit, checks readiness, opens the browser, and stops only its own services on Ctrl+C. Failed semantic startup visibly falls back to BM25 for that run.
- Actionable interface error messages for server, retrieval, key, provider and quota failures, without displaying credentials or provider response bodies.
- Evaluation summaries identify complete, partial and failed runs. No generated answers or no usable judge scores produces a nonzero exit code while retaining output evidence.
- RAGAS updated from 0.4.3 to 0.4.4. The course reference was rechecked at commit `76e77e18f76ddd789cccd40b2b1b032ce0a3ccf1`.
- Original specification and supplied course brief included under `docs/`.

## Checks actually performed

Environment: Linux, Python 3.12.14, CPU PyTorch 2.15.0+cpu. Full installed versions are in `2026-11-19/tested_versions.json`.

| Check | Result |
|---|---|
| Fresh isolated installation of RAGAS + development requirements | Passed |
| `python -m pip check` | No broken requirements |
| Complete automated suite, `python -m pytest -q` | **32 passed in 6.40 seconds** |
| Source parsing with Python 3.11 grammar | Passed |
| Dependency resolution targeting Windows Python 3.11 and 3.12 | Both resolved; these are dependency checks, not Windows execution |
| Real local launcher startup | MCP server and Streamlit became ready |
| Actual HTTP MCP tool calls | Both tools worked; search returned four passages and returns-policy metadata version 2.0 |
| Streamlit `AppTest` question submission against the running server | Four passages, including Returns, with no application error or exception |
| Launcher Ctrl+C cleanup on Linux | Exit 0; both owned services stopped and both ports closed |
| Actual semantic failure and BM25 fallback | Passed using offline mode, a nonexistent test model and an isolated temporary cache; UI and real MCP search became available in BM25 mode |
| Port/configuration handling | Active listener rejected without stopping it; local custom ports accepted; unsupported or credentialed URLs rejected |
| Actual MiniLM dense and hybrid retrieval | Completed all 50 authored questions |
| Actual RAGAS HuggingFace embedding adapter | Returned 384 finite dimensions using the downloaded MiniLM model in offline mode |

The environment's configured SOCKS proxy needed the optional `socksio` package for HTTPX. This is recorded in the test-environment versions; it is not a model or an API credential.

## Fresh retrieval measurements

Command:

```text
python evaluate.py --methods bm25 dense hybrid --split all --output outputs/validation_2026-11-19
```

The run completed with exit 0. All 50 cases were searched; averages below use the **45 policy-answerable cases**. Five cases without the requested policy answer/capability belong in the separate escalation review. The all split combines 10 development and 40 test questions, so these aggregate numbers should not be compared directly with the original test-only table.

| Method | Recall@1 | Recall@3 | MRR@3 |
|---|---:|---:|---:|
| BM25 | 0.8889 | 1.0000 | 0.9519 |
| MiniLM + Qdrant | 0.9111 | 0.9889 | 0.9667 |
| Hybrid | 0.9333 | 1.0000 | 0.9778 |

Raw summary, per-question rows, source hashes and question-set hash are in `2026-11-19/all_bm25-dense-hybrid_retrieval.json` and its `_rows.jsonl` companion. These are retrieval measurements on a small synthetic corpus, not generated-answer accuracy. No training or tuning was performed against these results. Warm-up and execution order affect timings, so they do not establish a relative speed advantage.

## Remaining limits

- Windows CMD execution, package installation on the user's machine, browser opening there and Windows process signaling remain to be confirmed. CMD files use CRLF and paths are quoted.
- No Groq key was configured. No live generated-answer or live RAGAS judge score is claimed. Automated judge/SDK checks use scripted responses or mocked HTTP, not actual quality measurements.
- The ZIP contains source, data, documents and evidence. Dependencies and model weights are downloaded by setup/first launch; it is not a fully offline installer.
- The current PDF lists a fine-tuning comparison. This starter has no such experiment. Its earlier email-exception claim has not been reverified in this update.
- Independent annotation review, real-company evaluation, the final report/presentation and GitHub publication remain project work.

## Primary references

- Course: https://github.com/Nadjib23/AI-Engineering-Course/tree/76e77e18f76ddd789cccd40b2b1b032ce0a3ccf1/labs
- RAGAS maintenance release: https://github.com/vibrantlabsai/ragas/releases/tag/v0.4.4
- Groq model used by the starter: https://console.groq.com/docs/model/openai/gpt-oss-20b
