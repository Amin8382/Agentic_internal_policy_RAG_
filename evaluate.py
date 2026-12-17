"""Reproducible retrieval metrics and an honest generation review worksheet."""
import argparse
import asyncio
import csv
import hashlib
import json
import os
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from importlib.util import find_spec
from dotenv import load_dotenv
from policydesk.documents import ROOT
from policydesk.retrieval import PolicyIndex


def metrics(relevant, ranked, k):
    """Section-level Recall@k and reciprocal rank; repeated sections count once."""
    relevant = set(relevant)
    if not relevant:
        return None  # Unanswerable cases belong in abstention evaluation.
    hits = set(ranked[:k]) & relevant
    first = next((i for i, section in enumerate(ranked[:k], 1) if section in relevant), None)
    return {"recall": len(hits) / len(relevant), "rr": 1 / first if first else 0.0}


def finish_status(summary, rows, *, generate=False, ragas=False):
    """Distinguish usable, incomplete and failed runs without discarding evidence."""
    summary.update(status="complete", exit_code=0, warnings=[])

    def warn(message, failed=False):
        summary["warnings"].append(message)
        if failed:
            summary["status"], summary["exit_code"] = "failed", 1
        elif summary["status"] != "failed":
            summary["status"] = "partial"

    if generate:
        succeeded = sum(bool(row.get("response")) and "generation_error" not in row for row in rows)
        summary["generation_coverage"] = {
            "attempted": len(rows), "succeeded": succeeded, "failed": len(rows) - succeeded,
        }
        if not succeeded:
            summary["generation"] = "No usable generated answers"
            warn("Generation produced no usable answers. Inspect generation_error in the saved rows.", failed=True)
        elif succeeded < len(rows):
            warn(f"Generation succeeded for {succeeded}/{len(rows)} cases; results have partial coverage.")

    if ragas:
        from policydesk.ragas_eval import METRICS
        reports = summary.get("ragas", {}).get("methods", {}).values()
        metrics = [method.get("metrics", {}).get(name, {}) for method in reports for name in METRICS]
        scored = sum(metric.get("scored", 0) for metric in metrics)
        errors = sum(metric.get("errors", 0) for metric in metrics)
        # Unanswerable cases are deliberately excluded and are not missing coverage.
        eligible = sum(row["answerable"] for row in rows) * len(METRICS)
        summary["ragas_coverage"] = {"eligible": eligible, "scored": scored, "errors": errors}
        if not scored or summary.get("ragas", {}).get("status") == "failed":
            warn("RAGAS produced no usable metric scores. Inspect its saved errors and skipped counts.", failed=True)
        elif scored < eligible:
            warn(f"RAGAS scored {scored}/{eligible} eligible metric values; inspect errors and skipped counts.")

    return summary["exit_code"]


def main():
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("--methods", nargs="+", choices=["bm25", "dense", "hybrid"], default=["bm25"])
    parser.add_argument("--split", choices=["dev", "test", "all"], default="test")
    parser.add_argument("--generate", action="store_true", help="Calls Groq for each case and creates a human-review worksheet")
    parser.add_argument("--ragas", action="store_true", help="Generate answers, then score with RAGAS (requires requirements-ragas.txt)")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs")
    args = parser.parse_args()
    if args.ragas:
        args.generate = True
        if find_spec("ragas") is None:
            parser.error("Install requirements-ragas.txt before using --ragas")
    if args.generate and not os.getenv("GROQ_API_KEY"):
        parser.error("--generate/--ragas requires GROQ_API_KEY; no simulated answers will be reported")
    index = PolicyIndex(dense=any(m != "bm25" for m in args.methods))
    question_file = ROOT / "evaluation/questions.jsonl"
    cases = [json.loads(line) for line in question_file.read_text(encoding="utf-8").splitlines()]
    cases = [c for c in cases if args.split == "all" or c["split"] == args.split]
    args.output.mkdir(parents=True, exist_ok=True)
    all_runs, review = [], []
    summary = {
        "run_utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
        "split": args.split, "questions": len(cases), "answerable_questions": sum(c["answerable"] for c in cases),
        "question_file_sha256": hashlib.sha256(question_file.read_bytes()).hexdigest(),
        "policy_hashes": {key: value["sha256"] for key, value in index.policies.items()},
        "embedding_model": os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2") if index.store else None,
        "generation_model": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b") if args.generate else None,
        "metric_unit": "policy section", "methods": {},
        "status": "running",
        "generation": "Human review pending" if args.generate else "Not run",
        "limitations": "Synthetic small corpus and authored questions; no claim of real-company accuracy. Retrieval excludes unanswerable cases. Latency excludes model loading and indexing.",
    }
    try:
        for method in args.methods:
            measurements, durations, statuses, abstentions, references_valid = [], [], [], [], []
            for case in cases:
                start = time.perf_counter()
                hits = index.search(case["question"], top_k=5, method=method)
                elapsed = (time.perf_counter() - start) * 1000
                ranked = [hit["metadata"]["section_id"] for hit in hits]
                row = {"id": case["id"], "method": method, "retrieved_sections": ranked, "retrieval_ms": elapsed,
                       "user_input": case["question"], "reference": case["reference_answer"],
                       "answerable": case["answerable"], "expected_status": case["expected_status"]}
                if case["answerable"]:
                    row["metrics"] = {str(k): metrics(case["relevant_sections"], ranked, k) for k in [1, 3, 4, 5]}
                    measurements.append(row["metrics"])
                if args.generate:
                    from policydesk.rag import generate, context_passages
                    row["retrieved_contexts"] = context_passages(hits[:4])
                    generation_start = time.perf_counter()
                    try:
                        # Match web application's top_k=4 evidence window.
                        result = generate(case["question"], hits[:4])
                        row["answer"] = result.model_dump()
                        # Assess the entire employee-facing response, including the instruction.
                        row["response"] = result.answer + "\nNext step: " + result.next_step
                        row["generation_ms"] = (time.perf_counter() - generation_start) * 1000
                        statuses.append(result.status == case["expected_status"])
                        if not case["answerable"]:
                            abstentions.append(result.status == "escalate")
                        available = {h["metadata"]["chunk_id"] for h in hits[:4]}
                        references_valid.extend(c in available for c in result.citations)
                        review.append({"id": case["id"], "method": method, "question": case["question"],
                            "reference_answer": case["reference_answer"], "generated_answer": result.answer,
                            "next_step": result.next_step, "status": result.status,
                            "citations": json.dumps(result.citations), "evidence": json.dumps(hits[:4]),
                            "correctness_0_2": "", "faithfulness_0_2": "", "citation_support_0_2": "",
                            "next_step_0_2": "", "reviewer": "", "notes": ""})
                    except Exception as exc:
                        row["generation_error"] = type(exc).__name__
                        statuses.append(False)
                        if not case["answerable"]:
                            abstentions.append(False)
                durations.append(elapsed)
                all_runs.append(row)
            result = {}
            for k in [1, 3, 4, 5]:
                result[f"Recall@{k}"] = statistics.mean(m[str(k)]["recall"] for m in measurements)
                result[f"MRR@{k}"] = statistics.mean(m[str(k)]["rr"] for m in measurements)
            result["mean_retrieval_ms"] = statistics.mean(durations)
            if args.generate:
                result["status_accuracy"] = statistics.mean(statuses)
                result["unanswerable_escalation_rate"] = statistics.mean(abstentions) if abstentions else None
                result["citation_id_validity"] = statistics.mean(references_valid) if references_valid else None
                result["generation_errors"] = sum("generation_error" in r for r in all_runs if r["method"] == method)
                result["generation_succeeded"] = len(cases) - result["generation_errors"]
            summary["methods"][method] = result
    finally:
        index.close()
    suffix = "_ragas" if args.ragas else "_generation" if args.generate else "_retrieval"
    stem = f"{args.split}_{'-'.join(args.methods)}{suffix}"
    (args.output / f"{stem}.json").write_text(json.dumps(summary, indent=2) + "\n")
    (args.output / f"{stem}_rows.jsonl").write_text("\n".join(json.dumps(r) for r in all_runs) + "\n")
    if review:
        with (args.output / f"{stem}_review.csv").open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(review[0]))
            writer.writeheader()
            writer.writerows(review)
    if args.ragas:
        # Generation data is already saved if judging encounters a setup failure.
        from policydesk.ragas_eval import run_ragas
        try:
            summary["ragas"] = asyncio.run(run_ragas(all_runs, args.output, stem))
        except Exception as exc:
            summary["ragas"] = {"status": "failed", "error": type(exc).__name__}
    exit_code = finish_status(summary, all_runs, generate=args.generate, ragas=args.ragas)
    (args.output / f"{stem}.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(json.dumps(summary, indent=2))
    for warning in summary["warnings"]:
        print(f"{'ERROR' if exit_code else 'WARNING'}: {warning} Outputs were saved to {args.output}.", file=sys.stderr)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
