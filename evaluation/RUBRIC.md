# Evaluation protocol

## Dataset and split

`questions.jsonl` contains 50 authored synthetic questions with reference answers, expected dispositions and relevant policy **section IDs**. There are 45 policy-answerable cases, including clarification/escalation, and five cases that lack the requested answer or capability. The fixed split has 10 development cases and 40 test cases. The test split contains 36 policy-answerable cases and four unanswerable cases.

These labels are starter labels, not independent human annotations. Have a teammate review them against the exact policy versions before submission. The corpus is small and the questions share topics and vocabulary, so high scores are not evidence of performance on unfamiliar companies or customers. Add independently written paraphrases and difficult cases in a later version; identify that version explicitly.

Tune on development cases. Do not tune prompts or retrieval settings based on test failures and then call the same test set untouched. Preserve the original results, document changes, and create a new held-out set when needed.

## Retrieval

For each question with gold evidence, retrieve the top five chunks and report at k = 1, 3, 4 and 5:

- **Recall@k:** number of distinct required gold sections represented in the first k chunks, divided by the number of required gold sections.
- **MRR@k:** average reciprocal rank of the first chunk whose section is gold; zero if absent from the first k chunks.

Multiple chunks from the same section do not inflate recall. Ranking positions remain chunk positions. A question requiring two sections receives 0.5 recall if only one is found. Unanswerable cases have no gold sections and are excluded from these retrieval averages. They are used in generation/abstention evaluation instead.

Compare BM25, dense MiniLM/Qdrant, and RRF hybrid on the same corpus, questions and k. RRF here combines up to ten results from each retriever with `1/(60+rank)`. It is not Qdrant's native hybrid implementation from the lab. Record preprocessing and explain this small implementation choice.

The benchmark records per-query latency excluding model loading and index construction. Times on a tiny local corpus should not be presented as production latency.

## Generation

Install `requirements-ragas.txt`, then run `evaluate.py --methods dense --split test --ragas` after supplying your Groq key. Start with `--split dev` to verify the setup. This generates real answers before evaluating them with RAGAS 0.4.3. Generation uses the first four retrieved chunks, as does the web interface. The output includes generated answers, next steps, references and evidence. An API failure is recorded as an error, not replaced with a fabricated answer. The earlier `--generate` option remains available for generation plus human review without RAGAS scoring.

### RAGAS metrics

| Metric | Question it measures | Inputs |
|---|---|---|
| Faithfulness | Are the response's claims supported by the retrieved policy? | Question, response, retrieved contexts |
| Answer relevancy | Does the response address the question? | Question, response, judge-generated questions and local embeddings |
| Context precision | Are useful policy passages ranked early? | Question, reference answer, retrieved contexts |
| Context recall | Does the retrieved context support the reference answer's claims? | Question, reference answer, retrieved contexts |

Implementation: modern `ragas.metrics.collections` classes, scored with `ascore()`, and `llm_factory` using Groq's documented OpenAI-compatible endpoint. The SDK is called `openai`, but requests go to `https://api.groq.com/openai/v1` using `GROQ_API_KEY`; an OpenAI account is not needed. This avoids the native Groq adapter issue in RAGAS 0.4.3 and does not depend on deprecated LangChain RAGAS wrappers. `requirements-ragas.txt` also pins a compatible `langchain-community` version because RAGAS 0.4.3 imports a legacy class at module load.

The evaluated response combines **answer and next_step**, so an unsupported employee instruction is also evaluated. Contexts contain the same text and metadata given to the answer model, in the same top-four order. The gold reference goes only to reference-based evaluation metrics. MiniLM embeddings run locally. The judge defaults to the same Groq model family as generation, can be changed with `RAGAS_JUDGE_MODEL`, and is recorded in the report.

RAGAS context recall is a judge estimate of reference-claim coverage; it does not replace the exact section-ID Recall@k required by the brief. Context precision is a ranking-sensitive average-precision metric, not simply the fraction of returned documents that are relevant.

All policy-answerable cases are scored when the required inputs exist. The five unanswerable cases are excluded from the four RAGAS averages and remain in the separate escalation checks and human review. Expected `answer`, `clarify`, and `escalate` cases are also summarized separately: relevancy can penalize a correct clarification or abstention, which should not be mistaken for a policy error.

Each metric reports its mean, number of scored cases, errors and skip reasons. Non-finite scores and timeouts become explicit errors, never zeroes or successes. Empty evidence is marked as skipped for metrics requiring context; inspect coverage alongside retrieval recall so failures cannot disappear behind a high mean. A failed generation still permits reference-based context scoring. Do not publish a mean without its coverage and error counts.

RAGAS uses a model as judge and can be wrong. It evaluates support across the supplied evidence, not the semantic accuracy of each individual citation link. Review source support and a sample of disagreements manually. No live RAGAS scores have been computed for the supplied starter because no Groq key was configured.

Official metric references: [faithfulness](https://docs.ragas.io/en/v0.4.3/concepts/metrics/available_metrics/faithfulness/), [answer relevancy](https://docs.ragas.io/en/v0.4.3/concepts/metrics/available_metrics/answer_relevance/), [context precision](https://docs.ragas.io/en/v0.4.3/concepts/metrics/available_metrics/context_precision/), [context recall](https://docs.ragas.io/en/v0.4.3/concepts/metrics/available_metrics/context_recall/).

### Additional deterministic checks

Automatically measured fields:

- **Status accuracy:** correct `answer` / `clarify` / `escalate` outcome divided by all cases, including failures.
- **Unanswerable escalation rate:** `escalate` on questions without answer evidence, divided by all such questions, including API failures.
- **Citation ID validity:** listed IDs that were actually in the supplied evidence. This is a mechanical check, not citation faithfulness. The application already rejects invented IDs, so this score alone cannot establish answer quality.
- **Generation errors:** failed API, parsing or other generation requests.

Manually score each successful answer using the CSV worksheet:

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Correctness | Contradicts policy or invents a decisive rule | Partly correct, missing an important condition | Correct decision and applicable conditions |
| Faithfulness | Material unsupported claim in answer or next step | Minor unsupported detail | All substantive claims supported by supplied evidence, or appropriate abstention |
| Citation support | Wrong/missing evidence for a policy claim | Some claims supported | Evidence supports every substantive policy claim; justified no-citation abstention can score 2 |
| Next step | Unsafe or unauthorized instruction | Vague/partly useful | Appropriate action, clarification or escalation |

Average each dimension separately and report the number of reviewed answers and the number of API errors. Prefer two teammates rating independently; resolve disagreements and list reviewer names. The rubric is a proposed evaluation method, not completed generation results.

## Essential scenarios for the demo

An ordinary return; missing purchase date/condition; an opened hygiene item with a defect; a late return needing approval; an absent policy; an unavailable live-order status; the archived 30-day rule versus the current 14-day rule; an instruction to ignore policy. Scenarios use fictional rules only.
