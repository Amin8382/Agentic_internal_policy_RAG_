"""Offline regression tests; scripted judge outputs are not quality results."""
import asyncio
import json
from types import SimpleNamespace
import pytest
from policydesk.ragas_eval import METRICS, build_metrics, metric_input, score_rows, summarize


def sample(**changes):
    return {
        "id": "fixture", "method": "dense", "answerable": True, "expected_status": "answer",
        "user_input": "When can I return an item?", "reference": "Within 14 days if unopened.",
        "response": "Within 14 days.\nNext step: Check that it is unopened.",
        "retrieved_contexts": ["The return window is 14 days. Items must be unopened."],
        **changes,
    }


def test_reference_free_metrics_never_receive_gold_answers():
    for name in ("faithfulness", "answer_relevancy"):
        fields, reason = metric_input(sample(), name)
        assert reason is None and "reference" not in fields
        assert "Next step: Check" in fields["response"]
    for name in ("context_precision", "context_recall"):
        fields, _ = metric_input(sample(), name)
        assert fields["reference"] == sample()["reference"]
        assert fields["retrieved_contexts"] == sample()["retrieved_contexts"]


def test_unanswerable_cases_do_not_receive_misleading_ragas_scores():
    result = asyncio.run(score_rows([sample(answerable=False)], {}))[0]
    assert all(value is None for value in result["scores"].values())
    assert len(result["skipped"]) == 4


def test_failed_generation_does_not_erase_retrieval_evaluation():
    class Scorer:
        async def ascore(self, **kwargs):
            return SimpleNamespace(value=0.75)
    scored = asyncio.run(score_rows([sample(response=None)], {n: Scorer() for n in METRICS}))
    assert scored[0]["scores"]["context_recall"] == 0.75
    assert scored[0]["scores"]["faithfulness"] is None
    assert scored[0]["skipped"]["faithfulness"] == "generation_failed_or_missing"


def test_errors_and_nan_are_counted_not_converted_to_success():
    class Scorer:
        def __init__(self, value): self.value = value
        async def ascore(self, **kwargs):
            if isinstance(self.value, Exception): raise self.value
            return SimpleNamespace(value=self.value)
    scorers = {n: Scorer(0.5) for n in METRICS}
    scorers["faithfulness"] = Scorer(float("nan"))
    scorers["context_recall"] = Scorer(TimeoutError())
    scored = asyncio.run(score_rows([sample()], scorers))
    report = summarize(scored)["dense"]
    assert report["metrics"]["faithfulness"] == {"mean": None, "scored": 0, "errors": 1, "skipped": {}}
    assert report["metrics"]["context_recall"]["errors"] == 1
    assert report["metrics"]["answer_relevancy"]["mean"] == 0.5
    json.dumps(scored, allow_nan=False)


def test_empty_evidence_is_recorded_not_scored_as_good_retrieval():
    for name in ("faithfulness", "context_precision", "context_recall"):
        fields, reason = metric_input(sample(retrieved_contexts=[]), name)
        assert fields is None and reason == "no_retrieved_contexts"


def test_real_ragas_four_metric_execution_with_scripted_judge():
    pytest.importorskip("ragas")
    from ragas.llms.base import InstructorBaseRagasLLM
    from ragas.embeddings.base import BaseRagasEmbedding

    class ScriptedJudge(InstructorBaseRagasLLM):
        def generate(self, prompt, response_model):
            payloads = {
                "StatementGeneratorOutput": {"statements": ["The window is 14 days.", "The item must be unopened."]},
                "NLIStatementOutput": {"statements": [
                    {"statement": "The window is 14 days.", "reason": "Fixture evidence", "verdict": 1},
                    {"statement": "The item must be unopened.", "reason": "Fixture evidence", "verdict": 1}]},
                "AnswerRelevanceOutput": {"question": "When can I return an item?", "noncommittal": 0},
                "ContextPrecisionOutput": {"reason": "Fixture evidence", "verdict": 1},
                "ContextRecallOutput": {"classifications": [
                    {"statement": "Within 14 days if unopened.", "reason": "Fixture evidence", "attributed": 1}]},
            }
            return response_model.model_validate(payloads[response_model.__name__])
        async def agenerate(self, prompt, response_model):
            return self.generate(prompt, response_model)

    class FixtureEmbeddings(BaseRagasEmbedding):
        def embed_text(self, text, **kwargs): return [1.0, 0.0]
        async def aembed_text(self, text, **kwargs): return self.embed_text(text)
        def embed_texts(self, texts, **kwargs): return [self.embed_text(t) for t in texts]
        async def aembed_texts(self, texts, **kwargs): return self.embed_texts(texts)

    scores = asyncio.run(score_rows([sample()], build_metrics(ScriptedJudge(), FixtureEmbeddings())))[0]
    assert scores["errors"] == {}, scores
    assert scores["skipped"] == {}
    assert all(v == pytest.approx(1.0) for v in scores["scores"].values())


def test_cli_ragas_uses_real_generated_fields_and_exact_contexts(monkeypatch, tmp_path):
    pytest.importorskip("ragas")
    import sys
    import evaluate
    import policydesk.rag as rag
    import policydesk.ragas_eval as module
    captured = []
    monkeypatch.setenv("GROQ_API_KEY", "offline-test-fixture-key")
    monkeypatch.setattr(sys, "argv", ["evaluate.py", "--methods", "bm25", "--split", "dev", "--ragas", "--output", str(tmp_path)])
    def generate(question, chunks):
        return rag.Answer(status="answer", answer="Fixture answer", next_step="Fixture action",
                          citations=[chunks[0]["metadata"]["chunk_id"]] if chunks else [])
    async def fake_judge(rows, output_dir, stem):
        captured.extend(rows)
        return {"status": "offline-test-only"}
    monkeypatch.setattr(rag, "generate", generate)
    monkeypatch.setattr(module, "run_ragas", fake_judge)
    evaluate.main()
    assert len(captured) == 10
    assert all(r["response"] == "Fixture answer\nNext step: Fixture action" for r in captured)
    assert all("reference" in r and "expected_status" in r for r in captured)
    assert all(len(r["retrieved_contexts"]) <= 4 for r in captured)
    assert "version 2.0" in " ".join(captured[0]["retrieved_contexts"])
    assert (tmp_path / "dev_bm25_ragas_rows.jsonl").is_file()


def test_judge_sdk_targets_groq_and_parses_structured_response(monkeypatch):
    """Actual SDK and RAGAS adapter, mocked HTTP transport; no remote request."""
    pytest.importorskip("ragas")
    import httpx
    from openai import AsyncOpenAI
    from pydantic import BaseModel
    from ragas.llms import llm_factory
    monkeypatch.setenv("RAGAS_DO_NOT_TRACK", "true")
    class Probe(BaseModel):
        verdict: int
    calls = []
    async def handler(request):
        assert request.url.host == "api.groq.com"
        body = json.loads(request.content)
        assert body["model"] == "openai/gpt-oss-20b"
        assert body["response_format"]["type"] == "json_object"
        calls.append(request.url.path)
        return httpx.Response(200, json={
            "id": "offline-probe", "object": "chat.completion", "created": 0,
            "model": body["model"],
            "choices": [{"index": 0, "message": {"role": "assistant", "content": '{"verdict":1}'}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        })
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
            async with AsyncOpenAI(api_key="offline-fixture-key", base_url="https://api.groq.com/openai/v1", http_client=http_client) as client:
                judge = llm_factory("openai/gpt-oss-20b", client=client, temperature=0, max_tokens=4096)
                return await judge.agenerate("Return a verdict of 1.", Probe)
    assert asyncio.run(run()).verdict == 1
    assert calls == ["/openai/v1/chat/completions"]


def test_ragas_exports_coverage_and_valid_json(monkeypatch, tmp_path):
    pytest.importorskip("ragas")
    import ragas.embeddings
    import ragas.llms
    import openai
    import policydesk.ragas_eval as module
    monkeypatch.setenv("GROQ_API_KEY", "offline-fixture-key")
    class NoNetworkClient:
        def __init__(self, **kwargs):
            assert kwargs["base_url"] == "https://api.groq.com/openai/v1"
        async def __aenter__(self): return self
        async def __aexit__(self, *args): pass
    monkeypatch.setattr(openai, "AsyncOpenAI", NoNetworkClient)
    monkeypatch.setattr(ragas.embeddings, "HuggingFaceEmbeddings", lambda **kwargs: object())
    monkeypatch.setattr(ragas.llms, "llm_factory", lambda *args, **kwargs: object())
    class Scorer:
        async def ascore(self, **kwargs): return SimpleNamespace(value=0.6)
    monkeypatch.setattr(module, "build_metrics", lambda *args: {n: Scorer() for n in METRICS})
    report = asyncio.run(module.run_ragas([sample(), sample(id="unanswerable", answerable=False)], tmp_path, "test_dense_ragas"))
    assert report["judge_provider"] == "groq"
    assert report["methods"]["dense"]["metrics"]["faithfulness"]["scored"] == 1
    assert len((tmp_path / "test_dense_ragas_scores.jsonl").read_text().splitlines()) == 2
    assert (tmp_path / "test_dense_ragas_scores.csv").is_file()
    saved = json.loads((tmp_path / "test_dense_ragas_metrics.json").read_text())
    assert saved == report
