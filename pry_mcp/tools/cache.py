"""Pry MCP tools for the searchable mega-search cache."""

from __future__ import annotations

import json
from typing import Any

from pry_mcp import search_cache

PRY_CACHE_TOOLS: list[dict[str, Any]] = [
    {
        "name": "pry_cache_search",
        "description": (
            "Search Pry's persistent FTS5 cache of every mega-search result "
            "(deduped by URL). Use when live engines are rate-limited or you want "
            "previous results for a topic without spending another query. "
            "Example: pry_cache_search(query='best rust web frameworks', limit=5) "
            "returns the cached rows for that topic and how many matched."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search terms."},
                "limit": {
                    "type": "integer",
                    "description": "Maximum cached rows to return (1-100, default 10).",
                    "default": 10,
                    "minimum": 1,
                    "maximum": 100,
                },
            },
            "required": ["query"],
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "count": {"type": "integer"},
                "results": {
                    "type": "array",
                    "items": {"type": "object"},
                },
            },
        },
    },
    {
        "name": "pry_cache_stats",
        "description": (
            "Return the size, freshness and on-disk path of Pry's persistent "
            "mega-search cache so you can tell whether a cached answer is worth "
            "trusting before re-querying the engines. Takes no arguments. "
            "Example: pry_cache_stats() -> {path, rows, newest}."
        ),
        "inputSchema": {"type": "object", "properties": {}, "required": []},
        "outputSchema": {
            "type": "object",
            "properties": {
                "path": {"type": "string"},
                "rows": {"type": "integer"},
            },
        },
    },
]


def _result(payload: dict[str, Any], error: bool = False) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": json.dumps(payload, indent=2)}], "isError": error}


def _search_payload(arguments: dict[str, Any]) -> dict[str, Any]:
    query = str(arguments.get("query") or "")
    if not query:
        return _result({"error": "missing query"}, error=True)
    rows = search_cache._search(query, int(arguments.get("limit") or 10))
    return _result({"query": query, "count": len(rows), "results": rows})


async def call_cache_tool(name: str, arguments: dict[str, Any]) -> Any:
    if name == "pry_cache_search":
        return _search_payload(arguments)
    if name == "pry_cache_stats":
        return _result(search_cache._stats())
    return None


__all__ = ["PRY_CACHE_TOOLS", "call_cache_tool"]
