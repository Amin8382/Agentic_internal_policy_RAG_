"""Two real MCP tools; local HTTP or stdio transport."""
import argparse
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
from policydesk.documents import ROOT, DATA
from policydesk.retrieval import PolicyIndex, Method


def make_server(index, port=8000):
    server = FastMCP("PolicyDesk", host="127.0.0.1", port=port, json_response=True)

    @server.tool()
    def search_policies(query: str, top_k: int = 4, method: Method = "dense") -> dict:
        """Retrieve passages from current approved company policies. Scores are not confidence."""
        return {"chunks": index.search(query, top_k, method)}

    @server.tool()
    def get_policy_metadata(policy_id: str) -> dict:
        """Read the current policy's title, version, source file and effective date."""
        return index.metadata(policy_id)

    return server


def main():
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("--dense", action="store_true", help="Load course MiniLM embeddings and Qdrant")
    parser.add_argument("--stdio", action="store_true")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    index = PolicyIndex(DATA, dense=args.dense)
    try:
        make_server(index, args.port).run(transport="stdio" if args.stdio else "streamable-http")
    finally:
        index.close()


if __name__ == "__main__":
    main()
