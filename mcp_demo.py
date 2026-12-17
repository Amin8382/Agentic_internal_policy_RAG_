"""Demonstrate an actual MCP client calling both tools, without an LLM."""
import asyncio
import json
from dotenv import load_dotenv
from policydesk.documents import ROOT
from policydesk.client import connect, call


async def main():
    async with connect() as session:
        print("Tools:", [t.name for t in (await session.list_tools()).tools])
        for name, args in [
            ("search_policies", {"query": "return unopened item within 14 days", "method": "bm25"}),
            ("get_policy_metadata", {"policy_id": "RET"}),
        ]:
            print(name, json.dumps(await call(session, name, args), indent=2))


if __name__ == "__main__":
    load_dotenv(ROOT / ".env")
    asyncio.run(main())
