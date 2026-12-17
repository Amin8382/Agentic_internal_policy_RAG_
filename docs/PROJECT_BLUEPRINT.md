# PolicyDesk — simple project blueprint

Prepared 5 November 2026. Working name: PolicyDesk.

**19 November source check:** the project PDF supplied in the current session explicitly lists a fine-tuning experiment. The email quoted below is a statement retained from the original starter; the original email is not among the files available for this update. No exemption or completed fine-tuning experiment is being claimed. This does not block running the existing RAG prototype.

## The idea in one sentence

An employee-facing assistant that answers customer-service and reception questions by retrieving the relevant passages from current internal company policies and showing its sources.

The policy is the authority. The model is a way to explain retrieved evidence. A return period, warranty exception, required document, deadline or approval rule must come from the supplied documents.

## A small, demonstrable scope

Use one fictional retailer, Demo Retail, and one employee audience. Cover returns, refunds, exchanges, warranties, delivery, complaints, reception and customer-information handling. Keep the first corpus and queries in English, matching the MiniLM baseline. French/Arabic support would require a multilingual embedding model and a separate multilingual evaluation; it is not claimed here.

Example scenario: “The item is unopened, complete, unused, bought 10 days ago, with a receipt. Can we accept a return?” The fictional current policy says 14 calendar days, so the assistant explains that the stated conditions fit the standard policy and cites the return-window section. If the date or condition is missing, it asks. If the request is late, it points to supervisor review. All numbers in these examples are invented teaching rules.

## Match the professor's requirements

| Requirement | Minimal implementation | Current status |
|---|---|---|
| Document management and RAG | Markdown/PDF ingestion, chunks, local Qdrant | Implemented; see verification record |
| Metadata and citations | ID, version, effective dates, source file, section/page, hash | Implemented |
| Support document updates | Change files/manifest and restart; rebuild excludes archived/deleted policies | Implemented and regression-tested |
| Tool calling / MCP | Real MCP server with `search_policies` and `get_policy_metadata`; actual client | Implemented; both tools are in the UI flow |
| LangChain / LangGraph | LangChain `ChatPromptTemplate`, structured Pydantic output and chain | LangChain used; both frameworks are not necessary |
| Retrieval benchmarking | Recall@1/3/4/5 and MRR@1/3/4/5, BM25/dense/hybrid | Runner implemented; actual available results in `evidence/` |
| Generation benchmarking | RAGAS faithfulness/relevancy/context precision/context recall, plus status/abstention checks and human review | Implemented; live model scores and human review pending |
| Web or mobile interface | Streamlit question form, evidence panel, policy catalogue | Web interface implemented |
| MCP client with 2 working tools (PDF) | `mcp_demo.py`, plus UI and integration tests | Included |
| At least 50 evaluation questions (PDF) | 50 labelled cases, 10 dev / 40 test | Included; teammate review still needed |
| GitHub repository and evolution | [Amin8382/Agentic_internal_policy_RAG_](https://github.com/Amin8382/Agentic_internal_policy_RAG_) | Project imported on 17 December 2026; subsequent commits track further work |
| Technical report | Outline in `docs/REPORT_OUTLINE.md` | Final report not yet written |
| Demo + presentation | Scenario sequence in `docs/DEMO_PLAN.md` | Run-through and final slides pending |

## Fine-tuning conflict to resolve

The supplied email says: “Fine-tuning / training small models is not mandatory”. The attached `AI_Engineering_Project_Topics.pdf`, page 2, lists running a fine-tuning experiment and comparing it with the original baseline under common expectations. These are inconsistent.

The first version follows the email's smaller scope and contains **no fine-tuning experiment**. Do not claim it satisfies that PDF bullet. Ask the professor: “Your email says fine-tuning is optional, whereas the attachment lists it as a common expectation. Is it required for our policy RAG project?” This does not block ingestion, MCP, the interface or evaluation.

If required, keep the RAG architecture and add one modest reranker fine-tuning experiment with separately authored training and validation pairs. Compare the pretrained and tuned reranker on the same held-out questions. The existing 50-question evaluation set must not become training data. Merely changing a prompt or using BM25 is not fine-tuning. This extension is proposed, not implemented.

## Relation to the proposed project topics

The idea is close to topic 3, “E-commerce Data and Policy Assistant,” narrowed to the policy-document side, and topic 5, “Secure Enterprise Knowledge Assistant,” without claiming its access-control features. The email permits a custom project. Olist, SQL routing, a customer database, authentication and an access-permission system are not needed for this deliberately narrow prototype unless the professor explicitly adds them to the scope.

## Design decisions

| Decision | Reason |
|---|---|
| One RAG chain | Easy to explain, debug and evaluate; every question retrieves policy evidence |
| LangChain rather than also adding LangGraph | This workflow has no need for a complex state machine |
| Qdrant in memory | Keeps the course technology while avoiding a Docker service; rebuild from files at startup |
| MiniLM baseline | Same English embedding model as the labs; lightweight enough for a small CPU demo |
| Groq ChatGroq | Same integration and model family used in the course |
| Two read-only MCP tools | Satisfies the explicit two-tool requirement with useful operations |
| Manual metadata manifest | Versions and approval status are authoritative human-entered facts |
| Structured answer | Employee sees guidance, next step, citations, and a clear disposition |
| BM25 comparison | Shows whether semantic search improves this small policy corpus rather than assuming it does |
| Synthetic policy corpus | Reproducible, shareable teaching data; no company documents were provided |

## What “agent” means in this baseline

The baseline is a tool-using RAG application, not an autonomous agent loop. Python calls the MCP tools in a fixed sequence, then the LLM produces the answer. The course's `bind_tools` / `ToolMessage` loop can be added later if the professor wants model-selected tool use, but the provided requirements explicitly accept MCP. Do not describe deterministic tool calls as autonomous reasoning.

## Build and learn in five small milestones

1. **Documents and retrieval:** read the sample returns policy, inspect its metadata, run BM25 and then dense retrieval. Explain why a passage was selected.
2. **Grounded generation:** add the Groq key, run a LangChain answer with citations, test missing facts and absent policy.
3. **MCP:** start the server, list tools, call both from `mcp_demo.py`, then show the same calls in the UI workflow.
4. **Benchmark:** freeze the labels, compare retrieval on the test split, run `evaluate.py --methods dense --split test --ragas`, review RAGAS scores and coverage, inspect answers and record failures.
5. **Submission:** organize real GitHub commits, write the report around actual evidence, prepare the demo and presentation. Resolve fine-tuning before claiming all requirements are fulfilled.

The email specifies teams of 2–4 students. Names and registration have not been inferred or submitted.
