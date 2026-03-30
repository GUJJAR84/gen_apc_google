"""
tools.py — MCP Server Tool Definitions for City Information Agent

This module defines the tools that will be exposed by the MCP server.
Each tool fetches structured data from the Wikipedia API and returns
it in a well-formed JSON response for the ADK agent to consume.
"""

import json
import urllib.parse
import httpx
from typing import Optional


# ─── Wikipedia API helpers ───────────────────────────────────────────────────

WIKIPEDIA_API_URL = "https://en.wikipedia.org/w/api.php"


async def _wiki_search(query: str, limit: int = 5) -> list[dict]:
    """
    Search Wikipedia for articles matching *query*.
    Returns a list of dicts: [{title, snippet, pageid}, ...]
    """
    params = {
        "action": "query",
        "list": "search",
        "srsearch": query,
        "srlimit": limit,
        "format": "json",
        "utf8": 1,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(WIKIPEDIA_API_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    results = []
    for item in data.get("query", {}).get("search", []):
        # Strip HTML tags from snippet
        snippet = item.get("snippet", "")
        import re
        snippet = re.sub(r"<[^>]+>", "", snippet)
        results.append({
            "title": item.get("title", ""),
            "snippet": snippet,
            "pageid": item.get("pageid"),
        })
    return results


async def _wiki_summary(title: str) -> dict:
    """
    Fetch the introductory extract + thumbnail for a Wikipedia article.
    """
    params = {
        "action": "query",
        "titles": title,
        "prop": "extracts|pageimages|info",
        "exintro": True,
        "explaintext": True,
        "pithumbsize": 400,
        "inprop": "url",
        "format": "json",
        "utf8": 1,
    }
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(WIKIPEDIA_API_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    pages = data.get("query", {}).get("pages", {})
    for _, page in pages.items():
        return {
            "title": page.get("title", title),
            "extract": page.get("extract", "No extract available."),
            "thumbnail": page.get("thumbnail", {}).get("source"),
            "url": page.get("fullurl", ""),
            "pageid": page.get("pageid"),
        }
    return {"title": title, "extract": "Article not found.", "url": ""}


# ─── Public tool functions (called by the MCP server) ───────────────────────

async def search_tourist_attractions(city: str) -> str:
    """
    Search for tourist attractions and famous places in a given city.

    Args:
        city: Name of the city (e.g. "Paris", "Tokyo", "New York").

    Returns:
        A JSON string containing a list of attractions with titles,
        short descriptions, and Wikipedia page IDs.
    """
    query = f"tourist attractions in {city}"
    results = await _wiki_search(query, limit=8)

    # Enrich the top results with summaries
    enriched = []
    for item in results[:5]:
        summary = await _wiki_summary(item["title"])
        enriched.append({
            "name": summary["title"],
            "description": summary["extract"][:500],
            "wikipedia_url": summary["url"],
            "thumbnail": summary.get("thumbnail"),
        })

    payload = {
        "city": city,
        "attractions_count": len(enriched),
        "attractions": enriched,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


async def get_place_details(place_name: str) -> str:
    """
    Get detailed information about a specific place or landmark.

    Args:
        place_name: Name of the place (e.g. "Eiffel Tower", "Taj Mahal").

    Returns:
        A JSON string with the place name, a detailed description,
        a thumbnail image URL, and a link to the Wikipedia article.
    """
    summary = await _wiki_summary(place_name)

    # Also grab related pages for "see also" suggestions
    related = await _wiki_search(f"{place_name} landmark", limit=3)
    related_names = [r["title"] for r in related if r["title"].lower() != place_name.lower()]

    payload = {
        "place": summary["title"],
        "description": summary["extract"],
        "wikipedia_url": summary["url"],
        "thumbnail": summary.get("thumbnail"),
        "related_places": related_names[:3],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


async def search_city_info(city: str) -> str:
    """
    Get general overview information about a city including
    history, geography, culture and notable facts.

    Args:
        city: Name of the city (e.g. "Rome", "Sydney").

    Returns:
        A JSON string with a city overview, key facts, and
        links to related Wikipedia articles.
    """
    summary = await _wiki_summary(city)

    # Search for related topics
    related_queries = [
        f"{city} history",
        f"{city} culture",
        f"{city} geography",
    ]
    related = []
    for q in related_queries:
        results = await _wiki_search(q, limit=2)
        for r in results:
            related.append({"topic": r["title"], "snippet": r["snippet"]})

    payload = {
        "city": city,
        "overview": summary["extract"],
        "wikipedia_url": summary["url"],
        "thumbnail": summary.get("thumbnail"),
        "related_topics": related[:6],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)
