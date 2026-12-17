"""Run the evaluation CLI offline and retain evidence when providers fail."""
import json
import sys
from types import SimpleNamespace

import evaluate
import policydesk.rag as rag
import policydesk.ragas_eval as ragas_eval


def answer(question, chunks):
    return rag.Answer(status="answer", answer="Offline fixture answer",
                      next_step="Check the policy", citations=[chunks[0]["metadata"]["chunk_id"]])


def unavailable(question, chunks):
    raise ConnectionError("Offline provider failure")


def judge(*, failing_metrics=()):
    class Scorer:
        def __init__(self, name):
            self.name = name

        async def ascore(self, **kwargs):
            if self.name in failing_metrics:
                raise TimeoutError("Offline judge failure")
            return SimpleNamespace(value=0.75)

    async def run(rows, output_dir, stem):
        scored = await ragas_eval.score_rows(rows, {name: Scorer(name) for name in ragas_eval.METRICS})
        return {"methods": ragas_eval.summarize(scored)}

    return run


def run_cli(monkeypatch, tmp_path, *, generate=answer, judge_run=None):
    monkeypatch.setenv("GROQ_API_KEY", "offline-fixture-key")
    monkeypatch.setattr(rag, "generate", generate)
    mode = "ragas" if judge_run is not None else "generation"
    if judge_run is not None:
        # The scorer fixture needs no RAGAS installation or remote API call.
        monkeypatch.setattr(evaluate, "find_spec", lambda name: object())
        monkeypatch.setattr(ragas_eval, "run_ragas", judge_run)
    monkeypatch.setattr(sys, "argv", [
        "evaluate.py", "--methods", "bm25", "--split", "dev",
        "--ragas" if judge_run is not None else "--generate", "--output", str(tmp_path),
    ])
    code = evaluate.main()
    stem = tmp_path / f"dev_bm25_{mode}"
    summary = json.loads(stem.with_suffix(".json").read_text())
    rows = [json.loads(line) for line in tmp_path.joinpath(f"{stem.name}_rows.jsonl").read_text().splitlines()]
    return code, summary, rows


def test_all_generation_failures_return_failure_but_save_retrieval(monkeypatch, tmp_path, capsys):
    code, summary, rows = run_cli(monkeypatch, tmp_path, generate=unavailable)
    assert code == summary["exit_code"] == 1
    assert summary["status"] == "failed"
    assert summary["generation_coverage"] == {"attempted": 10, "succeeded": 0, "failed": 10}
    assert summary["generation"] == "No usable generated answers"
    assert "Recall@3" in summary["methods"]["bm25"]
    assert len(rows) == 10 and all(row["generation_error"] == "ConnectionError" for row in rows)
    assert "no usable answers" in capsys.readouterr().err


def test_all_judge_failures_return_failure_but_save_answers(monkeypatch, tmp_path):
    code, summary, rows = run_cli(monkeypatch, tmp_path, judge_run=judge(failing_metrics=ragas_eval.METRICS))
    assert code == 1 and summary["status"] == "failed"
    assert summary["generation_coverage"]["succeeded"] == 10
    assert summary["ragas_coverage"] == {"eligible": 36, "scored": 0, "errors": 36}
    assert all(row["response"].startswith("Offline fixture answer") for row in rows)
    assert tmp_path.joinpath("dev_bm25_ragas_review.csv").is_file()


def test_failed_generation_still_scores_context_before_returning_failure(monkeypatch, tmp_path):
    code, summary, rows = run_cli(monkeypatch, tmp_path, generate=unavailable, judge_run=judge())
    assert code == 1 and summary["status"] == "failed"
    assert summary["ragas_coverage"] == {"eligible": 36, "scored": 18, "errors": 0}
    metrics = summary["ragas"]["methods"]["bm25"]["metrics"]
    assert metrics["context_recall"]["scored"] == 9
    assert metrics["faithfulness"]["scored"] == 0
    assert all(row["retrieved_contexts"] for row in rows)


def test_partial_generation_and_judging_warn_with_usable_results(monkeypatch, tmp_path, capsys):
    attempts = 0

    def sometimes(question, chunks):
        nonlocal attempts
        attempts += 1
        return unavailable(question, chunks) if attempts == 1 else answer(question, chunks)

    code, summary, _ = run_cli(monkeypatch, tmp_path, generate=sometimes,
                               judge_run=judge(failing_metrics=("faithfulness",)))
    assert code == 0 and summary["status"] == "partial"
    assert summary["generation_coverage"]["succeeded"] == 9
    assert 0 < summary["ragas_coverage"]["scored"] < summary["ragas_coverage"]["eligible"]
    assert len(summary["warnings"]) == 2
    assert "WARNING:" in capsys.readouterr().err


def test_deliberately_excluded_unanswerable_cases_are_not_partial(monkeypatch, tmp_path):
    code, summary, _ = run_cli(monkeypatch, tmp_path, judge_run=judge())
    assert code == 0 and summary["status"] == "complete"
    assert summary["ragas_coverage"] == {"eligible": 36, "scored": 36, "errors": 0}
    assert summary["warnings"] == []


def test_judge_setup_failure_returns_status_and_keeps_outputs(monkeypatch, tmp_path):
    async def broken(rows, output_dir, stem):
        raise RuntimeError("Offline setup failure")

    code, summary, rows = run_cli(monkeypatch, tmp_path, judge_run=broken)
    assert code == 1 and summary["status"] == "failed"
    assert summary["ragas"] == {"status": "failed", "error": "RuntimeError"}
    assert len(rows) == 10 and all("response" in row for row in rows)
