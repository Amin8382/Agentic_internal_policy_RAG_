# PolicyDesk

A small RAG assistant that helps a receptionist or customer-service employee answer questions from **the company's current internal policies**. PolicyDesk is a working project name.

Project repository: [Amin8382/Agentic_internal_policy_RAG_](https://github.com/Amin8382/Agentic_internal_policy_RAG_). See [repository status](docs/REPOSITORY_STATUS.md) for the import date, validation record and remaining work.

**Example:** an employee asks whether an unopened item bought 10 days ago can be returned. The application retrieves the returns policy, gives the conditions, cites the exact passage, and asks for missing facts when needed. It does not approve or execute a refund.

This starter follows Nadjib Bendaoud's AI Engineering labs: LangChain prompts and structured output, MiniLM embeddings, Qdrant retrieval, metadata, and sources. A real MCP server and a Streamlit interface connect the pieces.

## What is included

- Eight fictional Demo Retail policy documents, 25 sections, and one deliberately archived policy version.
- Markdown and text-PDF ingestion, section/page citations, file hashes, explicit versions and effective dates.
- Qdrant semantic retrieval, BM25 keyword retrieval, and reciprocal-rank-fusion hybrid retrieval.
- Two MCP tools used by the application: `search_policies` and `get_policy_metadata`.
- A LangChain structured-answer chain with `answer`, `clarify`, and `escalate` outcomes.
- A web page with question input, policy evidence and a policy catalogue.
- 50 authored evaluation questions: 10 development and 40 test cases, with reference answers and relevant policy sections.
- Retrieval evaluation, RAGAS evaluation of live answers and retrieved context, a human-review rubric, and automated regression tests.

The dataset is **synthetic teaching material**, not actual business policy, a legal interpretation, or a trained model dataset. Real company policy text would replace these examples.

## Architecture

```mermaid
flowchart TD
  P["Policy files + manifest"] --> I["Load current versions and split"]
  I --> Q["MiniLM + local Qdrant"]
  U["Employee · Streamlit"] --> R["RAG workflow"]
  R --> M["MCP policy tools"]
  M --> Q
  Q --> E["Passages + source metadata"]
  E --> L["LangChain prompt + Groq"]
  L --> V["Validate citation IDs"]
  V --> A["Answer · clarification · escalation"]
```

The baseline is a **controlled RAG workflow**: Python always retrieves evidence before calling the model. MCP is the tool communication protocol. The model formats and explains the evidence; it does not autonomously choose tools in this version. This meets the stated framework and MCP requirements without a separate planner, a multi-agent system or LangGraph. See `docs/PROJECT_BLUEPRINT.md` for the exact requirements mapping and the fine-tuning discrepancy.

## Start on Windows with the numbered launchers

Clone the project in PowerShell:

```powershell
git clone https://github.com/Amin8382/Agentic_internal_policy_RAG_.git PolicyDesk
cd PolicyDesk
```

You can also use **Code > Download ZIP**, extract it completely, and open the folder containing `app.py` and the numbered launchers.

1. Double-click **`1-SETUP.cmd`**. It creates or reuses the project's `.venv`, preserves `.env`, installs the application plus dense retrieval and RAGAS, and checks dependencies. Python 3.12 is preferred; Python 3.11 is also accepted. Existing global Python installations are not modified.
2. Double-click **`2-START.cmd`**. It starts the MCP server and Streamlit, checks readiness, and opens your browser. Keep that terminal open. Press **Ctrl+C** there to stop both services.
3. With no key, try **Search passages only**. For generated answers, add your Groq key to `.env`, restart the launcher, and turn off that switch if necessary.

The first semantic launch downloads MiniLM. If semantic startup fails or times out, the launcher visibly starts BM25 and selects it in the interface for that run. Saved settings are preserved. To request BM25 immediately: `.\2-START.cmd --bm25`.

**`3-EVALUATE.cmd`** offers BM25 retrieval on all 50 cases (no key) or a live dense RAGAS development run on 10 cases (uses the configured Groq account). Results go in `outputs/`. Failed runs return a nonzero exit code; partial coverage is explicitly reported. Check scored/error/skipped counts before interpreting means.

See `START_HERE.txt` for the short guide and `evidence/WINDOWS_READY_VALIDATION.md` for the checks performed on this updated package. The Windows launchers have been reviewed, and their Python helpers tested on Linux; execution on Windows remains to be confirmed on your PC.

## Start manually on Windows PowerShell

Open a PowerShell terminal in the cloned or extracted project folder containing `app.py`. Use **Python 3.12**. The commands use the virtual environment's Python directly, so activating a PowerShell script is unnecessary.

### 1. Verify the interface and tools without an API key

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

In `.env`, change `RETRIEVAL_METHOD=dense` to `RETRIEVAL_METHOD=bm25` for this initial test. Leave the API key blank.

Terminal 1, kept open:

```powershell
.\.venv\Scripts\python.exe -m policydesk.server
```

Terminal 2, in the same folder:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local address Streamlit prints, normally `http://localhost:8501`. With no API key the interface defaults to **Search passages only**. That mode demonstrates retrieval and MCP; it does not pretend to generate an answer.

In another terminal, demonstrate both MCP tools:

```powershell
.\.venv\Scripts\python.exe mcp_demo.py
```

### 2. Enable the course's semantic RAG

Stop the server with Ctrl+C. Install the embedding dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dense.txt
```

The first semantic run downloads `sentence-transformers/all-MiniLM-L6-v2`. CPU is sufficient for this small corpus. If PyTorch installation is unusually large, install its CPU build first using the command in the [official PyTorch installer](https://pytorch.org/get-started/locally/).

Edit `.env` locally:

```dotenv
GROQ_API_KEY=your_own_key_here
GROQ_MODEL=openai/gpt-oss-20b
RETRIEVAL_METHOD=dense
```

The model is the same family used in the course. API access and quotas depend on your account; no API key is included. Keep `.env` out of GitHub. Policy excerpts are sent to Groq when generation is enabled, so use the synthetic corpus for this demo.

Restart both terminals:

```powershell
# Terminal 1
.\.venv\Scripts\python.exe -m policydesk.server --dense
```

```powershell
# Terminal 2
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Use **dense** or **hybrid** in the sidebar and turn off **Search passages only**. The server loads the embeddings once. Qdrant runs locally inside the Python process; Docker is unnecessary.

On Linux/macOS, use `python3 -m venv .venv` and replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

## Run evaluations

No API key needed for retrieval:

```powershell
.\.venv\Scripts\python.exe evaluate.py --methods bm25 --split dev
.\.venv\Scripts\python.exe evaluate.py --methods bm25 dense hybrid --split test
```

Use **RAGAS** for the automatic generation/context benchmark. It uses your Groq key for the judge and local MiniLM embeddings for response relevancy; no OpenAI account is needed:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-ragas.txt
.\.venv\Scripts\python.exe evaluate.py --methods dense --split dev --ragas
```

`--ragas` generates actual answers and scores them with **faithfulness, answer relevancy, context precision, and context recall**. It also keeps the professor's Recall@k/MRR metrics and the escalation checks. Each sample contains the original question, exact top-four context passages, generated answer **and next step**, and a reference answer. Reference answers are never sent to the answer-generating model.

After the development run works, run the test split:

```powershell
.\.venv\Scripts\python.exe evaluate.py --methods dense --split test --ragas
```

The judge model is configurable using `RAGAS_JUDGE_MODEL` in `.env`; its default is `openai/gpt-oss-20b`. It uses the Groq service despite the model ID's `openai/` prefix. Using the same model for answers and judging can introduce bias; record both models in the report. RAGAS makes several judge calls per question and consumes your account quota. Requests are sequential; start with the development split.

For the dense test run, `outputs/test_dense_ragas_scores.csv` contains scores per question, `test_dense_ragas_metrics.json` contains averages and coverage/error counts, and the JSONL files preserve actual responses, evidence and scoring exclusions. Missing-policy cases retain their separate escalation evaluation. RAGAS does not establish that a particular citation supports a claim, so keep a small human review of the sources. See `evaluation/RUBRIC.md`.

To collect live answers and a human-review worksheet without the RAGAS judge:

```powershell
.\.venv\Scripts\python.exe evaluate.py --methods dense --split test --generate
```

To run all 50 cases for the final report, replace `--split test` with `--split all`. Preserve the separate test results. These commands instantiate their own index and do not require the MCP server.

Output files go to `outputs/`: summary JSON, per-question JSONL, and (when generation succeeds) a CSV review sheet. RAGAS results are additional files for `--ragas` runs. No RAGAS quality results are bundled: this environment did not have a Groq key.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Verified runs and limitations are recorded in `evidence/VALIDATION.md`.

## Update a policy

1. Add a `.md` document with `##` section headings, or a text-based `.pdf`, under `data/policies/`.
2. Add/update its entry in `data/manifest.json`. Keep the policy ID stable and change the version. Archive the superseded version. `effective_until` is exclusive; leave it `null` when open-ended.
3. Stop and restart the MCP server. It rebuilds the index from current, active documents. Deleted or archived sources therefore disappear from retrieval.
4. Check an old and a new question and rerun the evaluation. Never silently relabel the test set to make a score improve.

For this small project, rebuilding the whole in-memory index is simpler than incremental synchronization. The server uses a startup snapshot; restart on updates or when effective dates change. Markdown citations identify sections; PDF citations identify pages starting at 1. Scanned PDFs require OCR before ingestion.

## Understand the files in this order

| File | Purpose |
|---|---|
| `data/policies/ret.md` | Human-readable source policy |
| `data/manifest.json` | Versions, dates, ownership and source locations |
| `policydesk/documents.py` | Read, filter and chunk the documents |
| `policydesk/retrieval.py` | Find relevant policy passages |
| `policydesk/server.py` | Expose two MCP tools |
| `policydesk/client.py` | Call those tools from the application |
| `policydesk/rag.py` | Prompt, model, structured answer and source-ID checks |
| `app.py` | Web interface |
| `evaluate.py` | Measure retrieval and prepare generation review |
| `policydesk/ragas_eval.py` | Score actual responses and context with RAGAS |

## Project work still to complete

The supplied PDF lists fine-tuning as a common requirement; the earlier starter refers to an email exception that has not been reverified in this update. See the blueprint, and complete the experiment unless that exception is confirmed. Add your Groq key, run and review generation, have a teammate independently review the gold labels, replace/extend synthetic policies if appropriate, and write the final technical report and presentation from measured results. Record subsequent work and experiments in this repository with real, incremental commits. The existing validation records retain their original run dates.

## Known limits

This is an English, single-company, local classroom prototype. It has no login or role-based authorization, no conversational memory, no live order/stock database, no OCR, no automatic refund execution, and no autonomous agent planning. It has reference validation and a grounded prompt, not a guarantee against hallucinations or prompt injection. A human employee remains responsible for checking the cited policy. The small synthetic evaluation is a smoke benchmark, not an estimate of real-world reliability.

Source materials and exact course commit: `docs/COURSE_MAP.md`.
