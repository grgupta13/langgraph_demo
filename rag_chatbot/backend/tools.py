"""Load tools from the MCP servers."""
from datetime import timedelta

from langchain_mcp_adapters.client import MultiServerMCPClient

from backend.config import MCP_SERVERS
from backend.runtime import run

# Indexing a big PDF can take a while
MCP_SERVERS["rag"]["sse_read_timeout"] = timedelta(minutes=30)

client = MultiServerMCPClient(MCP_SERVERS)
all_tools = run(client.get_tools())

ingest_tool = next(t for t in all_tools if t.name == "ingest_pdf")
agent_tools = [t for t in all_tools if t.name != "ingest_pdf"]   # not for the model
