"""Actionable UI errors without displaying credentials or provider response bodies."""
from httpx import ConnectError, HTTPStatusError, TimeoutException


def _causes(error):
    """Unwrap the task groups used by the MCP client and preserve outer causes."""
    pending, seen, causes = [error], set(), []
    while pending:
        current = pending.pop(0)
        if id(current) in seen:
            continue
        seen.add(id(current))
        causes.append(current)
        if isinstance(current, BaseExceptionGroup):
            pending.extend(current.exceptions)
        if current.__cause__ is not None:
            pending.append(current.__cause__)
        elif current.__context__ is not None and not current.__suppress_context__:
            pending.append(current.__context__)
    return causes


def request_diagnostic(error):
    """Return safe, fixed guidance plus exception class names, never raw errors."""
    causes = _causes(error)
    types = ", ".join(dict.fromkeys(type(cause).__name__ for cause in causes))

    for cause in causes:
        if isinstance(cause, RuntimeError) and str(cause).startswith("MCP tool search_policies failed:"):
            if "Dense index unavailable. Install requirements-dense.txt and restart with --dense" in str(cause):
                return ("Dense retrieval is not enabled on the policy server. Stop that server with Ctrl+C, "
                        "then run `.\\.venv\\Scripts\\python.exe -m policydesk.server --dense`. "
                        "You can also select BM25 for a search without the embedding model.", types)
        if isinstance(cause, ValueError) and str(cause) == "Set GROQ_API_KEY in .env to enable answer generation":
            return ("Answer generation needs a Groq API key. Add GROQ_API_KEY to .env and restart Streamlit, "
                    "or turn on Search passages only.", types)

    # Inspect the SDK's structured status code, not its potentially sensitive body.
    provider_errors = [cause for cause in causes if type(cause).__module__.startswith("groq")]
    for cause in provider_errors:
        status = getattr(cause, "status_code", None)
        if status in (401, 403):
            return ("Groq rejected the API credentials or model access. Check GROQ_API_KEY and GROQ_MODEL "
                    "in .env, then restart Streamlit. Keep the key private.", types)
        if status == 429:
            return ("Groq's request or token limit was reached. Wait for your account limit to reset, then retry. "
                    "Search passages only remains available without a Groq request.", types)
        if status == 404:
            return ("Groq could not find the configured model or endpoint. Check GROQ_MODEL in .env "
                    "against the models available in your Groq account, then restart Streamlit.", types)
        if isinstance(status, int) and status >= 500:
            return ("Groq returned a service error. Retry later, or turn on Search passages only.", types)
        if status == 400:
            return ("Groq rejected the answer-generation request. Check that GROQ_MODEL supports tool calling "
                    "and is available in your account. Search passages only can still retrieve policies.", types)
    if provider_errors:
        return ("The Groq request could not be completed. Check your Internet connection and retry. "
                "Search passages only can still retrieve policies.", types)

    for cause in causes:
        if isinstance(cause, (ConnectError, ConnectionRefusedError)):
            return ("Cannot connect to the policy server. Start it in a separate terminal with "
                    "`.\\.venv\\Scripts\\python.exe -m policydesk.server --dense` and leave it running. "
                    "Check that MCP_URL in .env matches the server address and port.", types)
        if isinstance(cause, (TimeoutException, TimeoutError)):
            return ("The policy-server request timed out. Check its terminal for startup or model-download "
                    "errors, wait until it is ready, then retry.", types)
        if isinstance(cause, HTTPStatusError):
            return ("The configured MCP endpoint returned an HTTP error. Check MCP_URL in .env; "
                    "the default is http://127.0.0.1:8000/mcp. Restart Streamlit after changing it.", types)
        if isinstance(cause, ImportError):
            return ("A required Python package is missing or incompatible. Run "
                    "`.\\.venv\\Scripts\\python.exe -m pip install -r requirements-ragas.txt` "
                    "from the PolicyDesk folder, then restart the server and Streamlit.", types)

    return ("The request could not be completed. Retry once; if it fails again, share the error types below "
            "and the step you were running. Do not share your .env file or API key.", types)
