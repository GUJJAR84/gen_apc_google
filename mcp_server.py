"""
mcp_server.py — MCP Server exposing City Information tools

This module creates a FastMCP server that wraps the tool functions
defined in tools.py. It communicates via stdio transport (for local
development) and can also be started with SSE for remote deployment.

Usage (stdio, used by the ADK agent):
    python mcp_server.py

Usage (SSE, for remote deployment):
    python mcp_server.py --transport sse --port 8080
"""

import argparse
import asyncio
import sys

from mcp.server.fastmcp import FastMCP

from tools import (
    search_tourist_attractions,
    get_place_details,
    search_city_info,
)


# ─── Initialise the MCP Server ──────────────────────────────────────────────

mcp = FastMCP(
    name="CityInfoServer",
    instructions=(
        "This MCP server provides tools to look up information about cities, "
        "tourist attractions, and famous landmarks around the world. "
        "Data is sourced from Wikipedia."
    ),
)


# ─── Register tools on the server ───────────────────────────────────────────

@mcp.tool()
async def find_tourist_attractions(city: str) -> str:
    """
    Search for tourist attractions and famous places in a given city.
    Returns structured JSON with attraction names, descriptions, and links.

    Args:
        city: Name of the city (e.g. "Paris", "Tokyo", "New York").
    """
    return await search_tourist_attractions(city)


@mcp.tool()
async def get_landmark_details(place_name: str) -> str:
    """
    Get detailed information about a specific place or landmark,
    including description, images, and related places.

    Args:
        place_name: Name of the place (e.g. "Eiffel Tower", "Taj Mahal").
    """
    return await get_place_details(place_name)


@mcp.tool()
async def get_city_overview(city: str) -> str:
    """
    Get a general overview of a city including history, culture,
    geography, and notable facts.

    Args:
        city: Name of the city (e.g. "Rome", "Sydney").
    """
    return await search_city_info(city)


# ─── Entry point ─────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="City Information MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse"],
        default="stdio",
        help="Transport protocol (default: stdio)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Port for SSE transport (default: 8080)",
    )
    args = parser.parse_args()

    if args.transport == "sse":
        mcp.run(transport="sse", port=args.port)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
