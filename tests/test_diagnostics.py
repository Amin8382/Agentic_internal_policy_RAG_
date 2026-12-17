"""Setup failures stay actionable even inside MCP task groups, without secrets."""
import httpx
from groq import AuthenticationError, RateLimitError, APIConnectionError
from policydesk.diagnostics import request_diagnostic


def test_mcp_connection_error_is_unwrapped_without_exposing_url_credentials():
    request = httpx.Request("POST", "http://127.0.0.1:8000/mcp?key=private-test-key")
    inner = httpx.ConnectError("private-test-key: connection refused", request=request)
    error = ExceptionGroup("unhandled errors in a TaskGroup", [ExceptionGroup("nested", [inner])])
    message, error_types = request_diagnostic(error)
    assert "Cannot connect to the policy server" in message
    assert "ConnectError" in error_types
    assert "private-test-key" not in message + error_types


def test_dense_server_error_keeps_its_specific_recovery_instruction():
    error = RuntimeError("MCP tool search_policies failed: Dense index unavailable. "
                         "Install requirements-dense.txt and restart with --dense")
    message, _ = request_diagnostic(ExceptionGroup("MCP failed", [error]))
    assert "Dense retrieval is not enabled" in message
    assert "--dense" in message and "BM25" in message


def test_groq_auth_and_quota_errors_are_distinguished_without_provider_bodies():
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    for error_class, status, expected in (
        (AuthenticationError, 401, "credentials or model access"),
        (RateLimitError, 429, "request or token limit"),
    ):
        response = httpx.Response(status, request=request)
        error = error_class("private-test-key", response=response, body={"detail": "private-test-key"})
        message, error_types = request_diagnostic(error)
        assert expected in message
        assert "private-test-key" not in message + error_types


def test_groq_connection_cause_is_not_misdiagnosed_as_the_local_mcp_server():
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    error = APIConnectionError(request=request)
    error.__cause__ = httpx.ConnectError("connection refused", request=request)
    message, _ = request_diagnostic(error)
    assert "Groq request" in message
    assert "Cannot connect to the policy server" not in message


def test_unknown_error_does_not_echo_secrets():
    message, error_types = request_diagnostic(ValueError("private-test-key"))
    assert "share the error types" in message
    assert "ValueError" in error_types
    assert "private-test-key" not in message + error_types
