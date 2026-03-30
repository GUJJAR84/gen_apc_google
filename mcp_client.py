"""
mcp_client.py — MCP Client integration for Google ADK

This module provides a helper function that creates an MCPToolset
configured to connect to the City Information MCP Server via stdio.
The toolset is consumed by the ADK agent.
"""

import os
import sys

from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp import StdioServerParameters


def get_mcp_toolset() -> McpToolset:
    """
    Build and return an McpToolset that connects to the City Information
    MCP server (mcp_server.py) via stdio transport.

    The toolset discovers all tools exposed by the server and makes
    them available for the ADK agent to call.
    """
    # Resolve the path to the MCP server script relative to this file
    server_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")

    # Determine the Python executable (prefer the one running this process)
    python_cmd = sys.executable or "python"

    server_params = StdioServerParameters(
        command=python_cmd,
        args=[server_script],
        env={
            # Forward PATH so the subprocess can find dependencies
            "PATH": os.environ.get("PATH", ""),
            # Forward VIRTUAL_ENV if running inside one
            **({"VIRTUAL_ENV": os.environ["VIRTUAL_ENV"]} if "VIRTUAL_ENV" in os.environ else {}),
        },
    )

    return McpToolset(
        connection_params=StdioConnectionParams(
            server_params=server_params,
            timeout=60,
        ),
    )
