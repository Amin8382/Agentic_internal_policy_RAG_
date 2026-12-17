"""MCP client shared by the web interface and the demonstration."""
import json
import os
from contextlib import asynccontextmanager
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


@asynccontextmanager
async def connect():
    async with streamable_http_client(os.getenv("MCP_URL", "http://127.0.0.1:8000/mcp")) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def call(session, name, arguments):
    result = await session.call_tool(name, arguments)
    if result.isError:
        raise RuntimeError(f"MCP tool {name} failed: {result.content}")
    if result.structuredContent is not None:
        return result.structuredContent
    return json.loads(next(item.text for item in result.content if item.type == "text"))


async def retrieve(question, method="dense", top_k=4):
    async with connect() as session:
        result = await call(session, "search_policies", {"query": question, "top_k": top_k, "method": method})
        chunks = result["chunks"]
        # Both tools are exercised by the actual application, not just advertised.
        metadata = {}
        for policy_id in dict.fromkeys(c["metadata"]["policy_id"] for c in chunks):
            metadata[policy_id] = await call(session, "get_policy_metadata", {"policy_id": policy_id})
        return chunks, metadata
