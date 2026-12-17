# Five-minute demonstration

Prepare the embedding download and model API key before presenting. Start the MCP server and Streamlit. Use generated-answer mode only after verifying that the provider works.

1. **30 seconds — problem:** an employee needs the correct current policy while speaking to a customer. Open `ret.md` to show the knowledge source.
2. **60 seconds — normal request:** ask about an unopened, unused item bought 10 days ago with accessories and a receipt. Expand the returned source; show title, version and exact passage.
3. **45 seconds — missing information:** ask whether an item can be returned without specifying date or condition. Explain why a clarifying question is needed.
4. **45 seconds — escalation:** ask to approve a 25-day late return. Show the supervisor requirement. Then ask a question absent from the policies, such as employee leave days.
5. **45 seconds — versions and tools:** show the archived 30-day policy and the current 14-day policy. Run `mcp_demo.py` to list/call the two real tools. Explain that the UI uses the same MCP tools.
6. **45 seconds — evidence:** show the actual retrieval comparison, RAGAS score table with coverage, and a human-reviewed answer. State the synthetic-data limits and any untested components. If RAGAS has not been run with a live judge, show the evaluation command and say the results are pending.
7. **30 seconds — finish:** show the architecture and genuine repository commits. State the next improvement based on a measured failure.

If the provider fails, explicitly switch to “Search passages only” and say that generation is unavailable. Never present retrieved text or a scripted response as a live generated answer.

Suggested presentation: problem; data and policy versions; architecture; MCP and interface; retrieval/generation results; limits and conclusion. The supplied email does not set a required slide count.
