"""
agent.py — City Information Agent built with Google ADK

This module defines the ADK LlmAgent that acts as an MCP client.
It connects to the City Information MCP Server (mcp_server.py) via
stdio, discovers the tools exposed by that server, and uses them
to answer user queries about cities, landmarks, and attractions.

The agent can be:
  • Run interactively via `adk web` (requires __init__.py)
  • Used programmatically via the Runner in server.py
"""

import os
from dotenv import load_dotenv

from google.adk.agents.llm_agent import LlmAgent
from mcp_client import get_mcp_toolset

# ─── Load environment ───────────────────────────────────────────────────────
load_dotenv()

# ─── Agent system instruction ───────────────────────────────────────────────

AGENT_INSTRUCTION = """You are the **City Information Agent**, a knowledgeable
and friendly travel assistant powered by real-time data from Wikipedia.

Your capabilities (via MCP tools):
1. **find_tourist_attractions** — Search for tourist attractions in any city.
2. **get_landmark_details** — Retrieve detailed information about a specific
   place or landmark.
3. **get_city_overview** — Provide a general overview of a city (history,
   culture, geography).

Guidelines:
- Always call the appropriate MCP tool to fetch data before answering.
- Present information in a well-structured, readable format with headings,
  bullet points, and relevant links.
- If a user query is ambiguous, ask a clarifying question before calling tools.
- Include Wikipedia URLs so the user can read more.
- When listing attractions, provide a brief description for each one.
- Be enthusiastic and engaging — you love helping people explore the world!
- If a tool returns no results, let the user know politely and suggest
  alternative search terms.

Example interactions:
  User: "Find tourist attractions in Paris"
  → Call find_tourist_attractions(city="Paris") and format the results.

  User: "Tell me about the Eiffel Tower"
  → Call get_landmark_details(place_name="Eiffel Tower") and present details.

  User: "What are famous places in Tokyo?"
  → Call find_tourist_attractions(city="Tokyo") and list them.
"""

# ─── Build the agent ────────────────────────────────────────────────────────

# The MCP toolset connects to the local MCP server via stdio.
mcp_toolset = get_mcp_toolset()

root_agent = LlmAgent(
    model=os.getenv("AGENT_MODEL", "gemini-2.0-flash"),
    name="city_info_agent",
    instruction=AGENT_INSTRUCTION,
    tools=[mcp_toolset],
)
