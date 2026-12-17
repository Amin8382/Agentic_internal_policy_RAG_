# Technical report outline — complete after evaluation

This is an outline, not a finished report or a claim that generation evaluation has been run.

1. **Problem and users:** company-policy lookup for reception and customer-service staff. State the exact prototype boundaries.
2. **Requirements:** reproduce the mandatory email features and the PDF's additional MCP/evaluation expectations. Record the professor's resolution of the fine-tuning conflict.
3. **Data:** eight synthetic policies, active/archived versions, metadata, document hashes, section-level ground truth, authoring process and limits. If you replace the corpus, report its actual counts and provenance.
4. **Architecture:** ingestion, local Qdrant, MCP server/client, LangChain prompt, output schema, citation checks and UI. Distinguish fixed orchestration from autonomous agents.
5. **Implementation:** explain the most important functions and one complete request. Include package versions and reproduction commands.
6. **Retrieval results:** copy measured Recall@k/MRR@k and latency from the JSON evidence, comparing the same cases. Include one failure analysis. Never invent unavailable dense/hybrid results.
7. **Generation results:** run RAGAS with `--ragas`, report faithfulness, answer relevancy, context precision and context recall with judge/embedding model versions and scored/error/skipped counts. Keep Recall@k/MRR and separate abstention checks. Complete a human review of citation support and discuss judge disagreements. Leave this section explicitly pending until actual scores exist.
8. **Updates and reliability:** demonstrate the archived policy being excluded and a restart reflecting a changed document. Discuss snapshots, scanned PDFs, confidentiality, access control and hallucination limits relevant to this prototype.
9. **Fine-tuning:** only if confirmed required or voluntarily completed, document the original/tuned model, separate training data, held-out comparison and real results.
10. **Conclusion and next step:** state what is verified and what remains unverified. Include repository URL, genuine commit history, demo instructions and references.

Suggested tables: requirements traceability, document metadata, retrieval comparison and human generation scores. Do not present starter validation as a real-company deployment evaluation.
