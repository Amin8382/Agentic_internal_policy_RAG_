"""Run with: python -m streamlit run app.py"""
import asyncio
import os
import streamlit as st
from dotenv import load_dotenv
from policydesk.documents import ROOT, load_policies
from policydesk.rag import ask
from policydesk.client import retrieve
from policydesk.diagnostics import request_diagnostic

load_dotenv(ROOT / ".env")
st.set_page_config(page_title="PolicyDesk", page_icon="📖", layout="wide")
st.title("PolicyDesk")
st.caption("Company policies, ready at the service desk. Fictional Demo Retail classroom data.")
with st.sidebar:
    st.header("Your workspace")
    evidence_only = st.toggle("Search passages only", value=not bool(os.getenv("GROQ_API_KEY")))
    methods = ["dense", "bm25", "hybrid"]
    default = os.getenv("RETRIEVAL_METHOD", "dense")
    method = st.selectbox("Retrieval method", methods, index=methods.index(default) if default in methods else 0)
    st.caption("BM25 runs without a model download. Dense and hybrid require the server's --dense option.")
    st.caption("Ask a complete question each time; this first version has no conversation memory.")

ask_tab, policies_tab = st.tabs(["Ask a policy question", "Policy documents"])
with ask_tab:
    with st.form("question"):
        question = st.text_area("What does the employee need to know?",
                                placeholder="A customer has an unopened item bought 10 days ago and a receipt. Can we accept a return?",
                                max_chars=2000)
        submitted = st.form_submit_button("Find the policy", type="primary")
    if submitted and question.strip():
        try:
            with st.spinner("Checking current policies..."):
                if evidence_only:
                    chunks, metadata = asyncio.run(retrieve(question, method))
                    answer = None
                else:
                    answer, chunks, metadata = asyncio.run(ask(question, method))
            if answer:
                st.subheader({"answer": "Policy guidance", "clarify": "More information needed", "escalate": "Supervisor review"}[answer.status])
                st.write(answer.answer)
                st.info(answer.next_step)
                cited = set(answer.citations)
            else:
                st.info("Search results only. No answer was generated.")
                cited = set()
            st.subheader("Policy evidence")
            if not chunks:
                st.write("No matching passage found. Ask a supervisor.")
            for c in chunks:
                m = c["metadata"]
                label = f"{'Cited · ' if m['chunk_id'] in cited else ''}{m['title']} · {m['section']} · v{m['version']}"
                with st.expander(label, expanded=m["chunk_id"] in cited):
                    st.write(c["text"])
                    st.caption(f"Source: {m['file']} | Effective: {m['effective_from']} | Page: {m['page'] or 'section-based document'}")
                    st.code(m["chunk_id"], language=None)
        except Exception as exc:
            message, error_types = request_diagnostic(exc)
            st.error(message)
            st.caption(f"Error types: {error_types}")

with policies_tab:
    policies, _ = load_policies()
    st.dataframe([{k: m[k] for k in ("policy_id", "title", "version", "effective_from", "file")}
                  for m in policies.values()], hide_index=True, width="stretch")
    st.caption("To update documents: edit the policy files and manifest, then restart the MCP server. The server uses a startup snapshot; restart after every change.")
