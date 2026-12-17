# PolicyDesk repository status

## Project import - 17 December 2026

Repository: [Amin8382/Agentic_internal_policy_RAG_](https://github.com/Amin8382/Agentic_internal_policy_RAG_).

The initial project import comes from `PolicyDesk_Windows_Ready.zip`, prepared on 19 November 2026. The source archive SHA-256 is `10fadc759d2e2d8c82a02501f9eb16246cf53ced336cfada19625081aff024da`.

The project files are at the repository root. The import contains the Streamlit interface, policy ingestion and retrieval, two MCP tools and their client, RAGAS evaluation, 50 authored questions, eight active fictional policies, the archived policy version, Windows launchers, tests, specification, course brief and recorded validation results.

Publication changes add repository download instructions, Git line-ending settings, environment-file exclusions and this status record. Application and evaluation logic remain those of the prepared package.

## Existing validation evidence

The latest bundled execution record is dated **19 November 2026**. It records **32 passing tests**, actual HTTP MCP calls, a Streamlit question submission, launcher startup/shutdown and fallback checks, and a retrieval run across all 50 questions with BM25, MiniLM/Qdrant and hybrid search.

These are the original recorded runs, not new execution results from the repository import. Full details and limits are in [the validation record](../evidence/WINDOWS_READY_VALIDATION.md). Per-question results, hashes and installed versions are in [the dated evidence folder](../evidence/2026-11-19/).

## Work still pending

- Confirm installation and execution on the Windows development machine.
- Configure a Groq key locally and run live generated-answer and RAGAS judge evaluations.
- Independently review the evaluation labels and generated answers.
- Resolve the fine-tuning requirement and complete the experiment if required.
- Complete the final technical report and presentation from measured results.

For setup, follow [the README](../README.md) or [the short Windows guide](../START_HERE.txt).
