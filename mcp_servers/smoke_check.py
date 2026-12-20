"""Start the MCP server, connect as a client, list tools and call nf_status."""
import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    params = StdioServerParameters(command=sys.executable, args=["mcp_servers/core5g_server.py"])
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        listed = await session.list_tools()
        print("Tools:", [t.name for t in listed.tools])
        result = await session.call_tool("nf_status", {})
        print("nf_status:", result.content[0].text[:300])


asyncio.run(main())
