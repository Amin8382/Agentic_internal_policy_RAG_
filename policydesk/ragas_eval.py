"""RAGAS 0.4 metrics over actual PolicyDesk responses and their exact evidence.

Uses the modern metrics.collections API. This module's data preparation and
summary functions can be tested without RAGAS, downloads, or a provider key.
"""
import asyncio
import csv
import json
import math
import os
import statistics
from collections import Counter
from importlib.metadata import version

METRICS = ("faithfulness", "answer_relevancy", "context_precision", "context_recall")


def build_metrics(judge, embeddings):
    from ragas.metrics.collections import (
        Faithfulness, AnswerRelevancy, ContextPrecision, ContextRecall,
    )
    return {
        "faithfulness": Faithfulness(llm=judge),
        "answer_relevancy": AnswerRelevancy(llm=judge, embeddings=embeddings),
        "context_precision": ContextPrecision(llm=judge),
        "context_recall": ContextRecall(llm=judge),
    }


def metric_input(row, name):
    """Keep reference answers out of reference-free generation metrics."""
    fields = {"user_input": row["user_input"]}
    if name in ("faithfulness", "answer_relevancy"):
        if not row.get("response"):
            return None, "generation_failed_or_missing"
        fields["response"] = row["response"]
    if name != "answer_relevancy":
        if not row["retrieved_contexts"]:
            return None, "no_retrieved_contexts"
        fields["retrieved_contexts"] = row["retrieved_contexts"]
    if name in ("context_precision", "context_recall"):
        fields["reference"] = row["reference"]
    return fields, None


async def score_rows(rows, scorers, timeout=120):
    """Score sequentially to reduce quota bursts; retain errors and exclusions."""
    scored = []
    for row in rows:
        result = {
            "id": row["id"], "method": row["method"],
            "answerable": row["answerable"], "expected_status": row["expected_status"],
            "user_input": row["user_input"], "reference": row["reference"],
            "response": row.get("response"), "retrieved_contexts": row["retrieved_contexts"],
            "scores": {}, "errors": {}, "skipped": {},
        }
        for name in METRICS:
            result["scores"][name] = None
            if not row["answerable"]:
                result["skipped"][name] = "no_gold_policy_answer_use_escalation_evaluation"
                continue
            inputs, reason = metric_input(row, name)
            if reason:
                result["skipped"][name] = reason
                continue
            try:
                score = await asyncio.wait_for(scorers[name].ascore(**inputs), timeout)
                value = float(score.value)
                if math.isfinite(value):
                    result["scores"][name] = value
                else:
                    result["errors"][name] = "NonFiniteScore"
            except Exception as exc:
                # Keep raw provider errors/credentials out of exported reports.
                result["errors"][name] = type(exc).__name__
        scored.append(result)
    return scored


def summarize(scored):
    """Report coverage with every mean; never disguise failed scoring as zero."""
    def group(rows):
        report = {"rows": len(rows), "policy_answerable": sum(r["answerable"] for r in rows), "metrics": {}}
        for name in METRICS:
            values = [r["scores"][name] for r in rows if r["scores"][name] is not None]
            report["metrics"][name] = {
                "mean": statistics.mean(values) if values else None,
                "scored": len(values),
                "errors": sum(name in r["errors"] for r in rows),
                "skipped": dict(Counter(r["skipped"][name] for r in rows if name in r["skipped"])),
            }
        return report
    report = {}
    for method in dict.fromkeys(r["method"] for r in scored):
        rows = [r for r in scored if r["method"] == method]
        report[method] = group(rows)
        report[method]["by_expected_status"] = {
            status: group([r for r in rows if r["expected_status"] == status])
            for status in ("answer", "clarify", "escalate")
        }
    return report


async def run_ragas(rows, output_dir, stem):
    """Use the configured Groq judge and local MiniLM embeddings; save results."""
    # Opt out of RAGAS usage telemetry for this local project.
    os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")
    from openai import AsyncOpenAI
    from ragas.llms import llm_factory
    from ragas.embeddings import HuggingFaceEmbeddings

    judge_model = os.getenv("RAGAS_JUDGE_MODEL") or os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
    embedding_model = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    embeddings = HuggingFaceEmbeddings(model=embedding_model, device="cpu")
    # Groq's documented OpenAI-compatible endpoint avoids a broken native-Groq
    # adapter in RAGAS 0.4.3. This still sends requests only to Groq.
    async with AsyncOpenAI(api_key=os.environ["GROQ_API_KEY"], base_url="https://api.groq.com/openai/v1",
                           timeout=60, max_retries=2) as client:
        judge = llm_factory(judge_model, client=client, temperature=0, max_tokens=4096)
        scored = await score_rows(rows, build_metrics(judge, embeddings))
    summary = {
        "ragas_version": version("ragas"), "judge_provider": "groq", "judge_model": judge_model,
        "embedding_model": embedding_model, "context_k": 4,
        "response_fields": ["answer", "next_step"], "methods": summarize(scored),
        "notes": [
            "Means use finite scores only; check scored/errors/skipped counts.",
            "Unanswerable questions retain separate escalation checks and human review.",
            "Relevancy may penalize correct clarification or escalation; inspect expected-status groups.",
            "LLM-judge scores are estimates, not proof of correctness or citation support.",
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / f"{stem}_metrics.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    (output_dir / f"{stem}_scores.jsonl").write_text(
        "\n".join(json.dumps(r, allow_nan=False) for r in scored) + "\n")
    with (output_dir / f"{stem}_scores.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=["id", "method", "expected_status", *METRICS, "errors", "skipped"])
        writer.writeheader()
        for row in scored:
            writer.writerow({"id": row["id"], "method": row["method"], "expected_status": row["expected_status"],
                             **row["scores"], "errors": json.dumps(row["errors"]), "skipped": json.dumps(row["skipped"])})
    return summary
