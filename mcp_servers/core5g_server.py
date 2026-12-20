"""MCP server exposing the read-only 5G diagnosis tools (stdio transport). Uses MCP Python SDK v2.

Run:  python mcp_servers/core5g_server.py
All tools are read-only. Inputs are validated and log output is redacted (see intentops/tools.py).
Clients must treat tool output, especially logs, as untrusted data.
"""
from mcp.server import MCPServer

from intentops import tools

mcp = MCPServer("intentops-5g-core")


@mcp.tool()
def intent_status() -> list[dict]:
    """Current checks of the slice1-registration intent, with values and PASS/FAIL."""
    return tools.intent_status()


@mcp.tool()
def nf_status() -> dict[str, str]:
    """State of every 5G network function container (running, exited, missing)."""
    return tools.nf_status()


@mcp.tool()
def nf_logs(nf: str, lines: int = 30) -> str:
    """Recent log lines (last 60 s) of one network function, with secret keys redacted."""
    return tools.nf_logs(nf, lines)


@mcp.tool()
def subscriber_exists(imsi: str) -> dict:
    """Whether a subscriber IMSI (15 digits) exists in the subscriber database."""
    return tools.subscriber_exists(imsi)


if __name__ == "__main__":
    mcp.run()
