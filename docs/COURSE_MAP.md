# Mapping to the inspected course labs

Source: [Nadjib23/AI-Engineering-Course](https://github.com/Nadjib23/AI-Engineering-Course/tree/main/labs).
Inspected reference: commit `2b0c4d78f992dce0a6349121e543ff8dddce94d4`, retrieved 5 November 2026. The table links to that fixed reference so later course edits do not change these comparisons.

Rechecked on 19 November 2026 against the course's current main commit [`76e77e18f76ddd789cccd40b2b1b032ce0a3ccf1`](https://github.com/Nadjib23/AI-Engineering-Course/commit/76e77e18f76ddd789cccd40b2b1b032ce0a3ccf1). The Groq, MiniLM, Qdrant, metadata, sparse/hybrid retrieval and evaluation concepts still align. PolicyDesk remains a separate original application; the professor's repository has not been modified.

| Course example | What PolicyDesk applies |
|---|---|
| [04 — chat prompt templates](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/01-prompt-engineering/04-langchain_chat_prompt_template.py) | Separate system instructions, employee question and retrieved evidence |
| [05 — chains](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/02-chains-and-output-parsing/05-langchain_chains.py) | `prompt | model` composition |
| [06 — output parsers](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/02-chains-and-output-parsing/06-langchain_output_parsers.py) | Pydantic answer schema and `with_structured_output` |
| [08 — tools](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/03-session-tools-and-agents/08-langchain_tools.py) | Typed, described tool operations; MCP exposes equivalent server schemas |
| [09 — agent loop](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/03-session-tools-and-agents/09-langchain_tool_agent.py) | Explains optional future model-selected calls; baseline deliberately uses fixed retrieval |
| [10bis — ingest multiple files](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/04-rag/10bis-init_qdrant_with_multiple_files.py) | Read several documents, split them, embed chunks and build Qdrant |
| [11 — Qdrant retrieval](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/04-rag/11-qdrant_retreival.py) | Retrieve passages using similarity search |
| [12 — RAG chain](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/04-rag/12-rag_inside_chain.py) | Evidence plus question enters a generation prompt |
| [14 — metadata](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/04-rag/14-adding_metadata.py) | File hashes and source metadata; extended with policy version/effective dates |
| [15bis — dense, sparse and hybrid](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/04-rag/15bis-dense_vs_sparse_vs_hybrid.py) | Compare dense Qdrant against BM25 and a simple hybrid; this starter uses rank_bm25 rather than FastEmbedSparse |
| [RAG with sources exercise](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/99-exercices/rag_with_sources.py) | Answers carry citations, checked against actual retrieved IDs |
| [Invoice interface exercise](https://github.com/Nadjib23/AI-Engineering-Course/blob/2b0c4d78f992dce0a6349121e543ff8dddce94d4/labs/99-exercices/invoices_extractor/app.py) | Streamlit interface; PolicyDesk connects it to actual retrieval |

Query rewriting, chat memory and reranking also appear in the labs. They are follow-up experiments, not prerequisites for this first version. The inspected repository tree has LangChain-based examples; it does not require implementing a separate LangGraph system for this idea.

The starter is original project code using the course's concepts, not a mirror of the professor's repository.

## API references checked for implementation

- [LangChain Qdrant integration](https://docs.langchain.com/oss/python/integrations/vectorstores/qdrant): local/in-memory Qdrant and vector-store API.
- [LangChain Groq integration](https://docs.langchain.com/oss/python/integrations/chat/groq): ChatGroq and structured output.
- [Official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk): FastMCP, clients and transports. This project pins SDK 1.30.0; do not copy v2 transport signatures into the v1 code.
- [Groq model catalogue](https://console.groq.com/docs/models): configurable model availability, not a promise about account quota.
- [RAGAS 0.4.3 metrics](https://docs.ragas.io/en/v0.4.3/concepts/metrics/available_metrics/): the project's evaluation framework for faithfulness, answer relevancy and context precision/recall. This is an added evaluation component, not a claim that a RAGAS lab exists in the inspected course tree.
- [Groq OpenAI-compatible API](https://console.groq.com/docs/openai): the RAGAS judge uses this endpoint with the existing Groq key.

## Maintenance update, 19 November 2026

The Windows-ready package pins [RAGAS 0.4.4](https://github.com/vibrantlabsai/ragas/releases/tag/v0.4.4), released 14 November. This release repairs optional VertexAI imports and other adapter issues. Earlier evidence files retain their original RAGAS 0.4.3 version and date; see `evidence/WINDOWS_READY_VALIDATION.md` for this package's checks. No live quality score is inferred from an installation check.
