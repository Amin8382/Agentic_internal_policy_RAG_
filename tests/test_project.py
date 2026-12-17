"""Regression checks for policy provenance, versioning, metrics, and MCP."""
import asyncio
import json
import shutil
import sys
from datetime import date
from pathlib import Path
import pytest
from langchain_core.runnables import RunnableLambda
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from policydesk.documents import DATA, ROOT, load_policies
from policydesk.client import call
from policydesk.retrieval import PolicyIndex
from policydesk.rag import Answer, check_citations, generate
from evaluate import metrics


def test_only_current_return_policy_is_loaded():
    policies, chunks = load_policies()
    assert policies["RET"]["version"] == "2.0"
    assert all("30 calendar days" not in c.page_content for c in chunks)
    assert all(c.metadata["status"] == "active" for c in chunks)


def test_future_policies_do_not_leak(tmp_path):
    shutil.copytree(DATA, tmp_path / "data")
    path = tmp_path / "data/manifest.json"
    manifest = json.loads(path.read_text())
    manifest[0]["effective_from"] = "2099-01-01"
    path.write_text(json.dumps(manifest))
    policies, _ = load_policies(tmp_path / "data", as_of=date(2026, 11, 5))
    assert "RET" not in policies


def test_overlapping_versions_fail_instead_of_choosing_arbitrarily(tmp_path):
    shutil.copytree(DATA, tmp_path / "data")
    path = tmp_path / "data/manifest.json"
    manifest = json.loads(path.read_text())
    manifest.append({**manifest[0], "version": "3.0"})
    path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="Overlapping"):
        load_policies(tmp_path / "data")


def test_full_rebuild_removes_deleted_documents(tmp_path):
    shutil.copytree(DATA, tmp_path / "data")
    before = PolicyIndex(tmp_path / "data")
    path = tmp_path / "data/manifest.json"
    path.write_text(json.dumps([x for x in json.loads(path.read_text()) if x["policy_id"] != "RET"]))
    after = PolicyIndex(tmp_path / "data")
    assert "RET" in before.policies and "RET" not in after.policies
    assert all(c.metadata["policy_id"] != "RET" for c in after.chunks)


def test_metrics_count_multiple_required_sources_and_no_hits():
    assert metrics(["a", "b"], ["x", "a", "a"], 3) == {"recall": 0.5, "rr": 0.5}
    assert metrics(["a"], ["x"], 3) == {"recall": 0, "rr": 0}
    assert metrics([], ["x"], 3) is None


def test_evaluation_references_resolve_and_split_is_fixed():
    _, chunks = load_policies()
    valid = {c.metadata["section_id"] for c in chunks}
    cases = [json.loads(line) for line in (ROOT / "evaluation/questions.jsonl").read_text().splitlines()]
    assert len(cases) == 50 and len({c["id"] for c in cases}) == 50
    assert sum(c["split"] == "dev" for c in cases) == 10
    assert sum(not c["answerable"] for c in cases) == 5
    assert all(set(c["relevant_sections"]) <= valid for c in cases)


@pytest.mark.parametrize("citations", [[], ["invented-policy:0"]])
def test_uncited_or_fabricated_sources_cannot_be_shown_as_answers(citations):
    result = Answer(status="answer", answer="Return it anytime.", next_step="Approve it.", citations=citations)
    assert check_citations(result, []).status == "escalate"


def test_empty_evidence_does_not_call_an_llm():
    class MustNotRun:
        def with_structured_output(self, *args, **kwargs):
            raise AssertionError("No evidence must short-circuit generation")
    assert generate("How many leave days?", [], llm=MustNotRun()).status == "escalate"


def test_langchain_pipeline_keeps_source_ids():
    chunks = PolicyIndex().search("return window unopened", method="bm25")
    source = chunks[0]["metadata"]["chunk_id"]
    class StubModel:
        def with_structured_output(self, schema, **kwargs):
            return RunnableLambda(lambda prompt: Answer(status="answer", answer="Test response",
                                  next_step="Check conditions", citations=[source]))
    assert generate("return window", chunks, StubModel()).citations == [source]


def test_qdrant_wiring_without_downloading_a_model():
    from langchain_core.embeddings import DeterministicFakeEmbedding
    index = PolicyIndex(dense=True, embeddings=DeterministicFakeEmbedding(size=16))
    try:
        for method in ("dense", "hybrid"):
            result = index.search("return unopened item", method=method)
            assert len(result) == 4
            assert all(r["metadata"]["status"] == "active" for r in result)
    finally:
        index.close()


def test_actual_mcp_round_trip_exercises_both_tools_and_errors():
    async def run():
        params = StdioServerParameters(command=sys.executable, args=["-m", "policydesk.server", "--stdio"], cwd=str(ROOT))
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                names = {tool.name for tool in (await session.list_tools()).tools}
                assert names == {"search_policies", "get_policy_metadata"}
                result = await call(session, "search_policies", {"query": "return unopened within 14 days", "method": "bm25"})
                assert result["chunks"]
                metadata = await call(session, "get_policy_metadata", {"policy_id": "RET"})
                assert metadata["version"] == "2.0"
                bad = await session.call_tool("get_policy_metadata", {"policy_id": "NOT-A-POLICY"})
                assert bad.isError
    asyncio.run(run())
