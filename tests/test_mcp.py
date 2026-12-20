"""The MCP server must expose exactly the 4 read-only tools (checked through a real MCP client)."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

READ_ONLY_TOOLS = {"intent_status", "nf_status", "nf_logs", "subscriber_exists"}


async def _list_tool_names() -> set[str]:
    params = StdioServerParameters(command=sys.executable, args=["mcp_servers/core5g_server.py"])
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        listed = await session.list_tools()
        return {tool.name for tool in listed.tools}


def test_mcp_exposes_only_read_only_tools():
    assert asyncio.run(_list_tool_names()) == READ_ONLY_TOOLS
