"""Pry - MCP tool definition: consensus web search across every engine.

Returns a merged SERP. Every engine is queried concurrently and hits are
ranked by how many engines independently surfaced them, so the answer is
stronger than any single provider can give. Backed by
:mod:`pry.engine.mega_search`.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.

from __future__ import annotations

import json
import logging
from typing import Any

logger = logging.getLogger(__name__)

PRY_MEGA_SEARCH_TOOLS: list[dict[str, Any]] = [
    {
        "name": "pry_mega_search",
        "description": (
            "Search the web with EVERY engine at once and return one consensus-ranked "
            "list. Ten independent engines (Google via Bright Data when configured, "
            "SearXNG, Bing, DuckDuckGo, Startpage, Mojeek, Seznam, Wikipedia, Hacker "
            "News, Mwmbl) are queried in parallel, results are deduplicated, each hit "
            "is ranked by cross-engine agreement, and the merged pool is then "
            "semantically reranked with Qwen3-Reranker-8B (automatic failover to "
            "Qwen3-Reranker-0.6B, then consensus order, so rerank can never take "
            "search down). Use this for the best possible answer to a factual question "
            "without page bodies; for full-page reading use pry_search instead. "
            "Results carry 'consensus' (engine count), 'sources' and optional "
            "'rerank_score'; engines_ok / engines_failed / engines_timeout and "
            "'rerank' report the lanes that answered. Pass rerank=false to skip the "
            "semantic rerank; topic='news' asks Google News + Bing News. Example: "
            "pry_mega_search(query='best rust web frameworks 2026', num_results=10)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search terms."},
                "num_results": {
                    "type": "integer",
                    "description": "How many merged results to return (default 10).",
                    "default": 10,
                },
                "rerank": {
                    "type": "boolean",
                    "description": "Semantically rerank with Qwen3-Reranker-8B (failover 0.6B, then consensus). Default true.",
                    "default": True,
                },
                "topic": {
                    "type": "string",
                    "enum": ["web", "news"],
                    "description": "web (default) asks the ten web engines; news asks Google News + Bing News.",
                    "default": "web",
                },
            },
            "required": ["query"],
        },
        "outputSchema": {
            "type": "object",
            "properties": {
                "results": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "url": {"type": "string", "description": "Result URL."},
                            "title": {"type": "string", "description": "Result title."},
                            "snippet": {"type": "string", "description": "Result snippet."},
                            "consensus": {
                                "type": "integer",
                                "description": "How many engines surfaced this URL.",
                            },
                            "sources": {
                                "type": "array",
                                "items": {"type": "string"},
                                "description": "Which engines found it.",
                            },
                        },
                    },
                },
                "total": {
                    "type": "integer",
                    "description": "Unique results before the limit.",
                },
                "query": {"type": "string", "description": "The query that was run."},
                "engines": {"description": "Per-engine status detail."},
                "engines_ok": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Engines that returned results.",
                },
                "engines_failed": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Engines that returned nothing this run.",
                },
            },
            "required": ["results"],
        },
    }
]

_TOOL_FNS = {"pry_mega_search": "mega_search"}


def _kwargs(arguments: dict[str, Any]) -> dict[str, Any]:
    """Map MCP arguments onto :func:`pry.engine.mega_search.mega_search`."""
    from pry.engine.mega_search import SearchOptions  # lazy: keeps import light

    return {
        "query": str(arguments.get("query") or ""),
        "num_results": int(arguments.get("num_results") or 10),
        "options": SearchOptions(
            rerank=bool(arguments.get("rerank", True)),
            topic=str(arguments.get("topic") or "web"),
        ),
    }


async def call_mega_search_tool(name: str, arguments: dict[str, Any]) -> Any:
    """Dispatch ``pry_mega_search`` to the consensus engine.

    Returns ``None`` for other tool names so callers fall through, and a
    readable error if the engine has not landed.
    """
    if name not in _TOOL_FNS:
        return None
    try:
        from pry.engine.mega_search import mega_search
    except Exception as exc:  # noqa: BLE001 - degrade, never crash the server
        logger.warning(
            "suppressed %s in call_mega_search_tool (mega_search.py:121): %s",
            "Exception",
            exc,
        )
        return {
            "content": [
                {
                    "type": "text",
                    "text": json.dumps(
                        {
                            "error": (
                                f"Tool {name} is not available yet: the consensus search "
                                f"engine could not be imported ({exc})."
                            ),
                            "code": "MODULE_UNAVAILABLE",
                        }
                    ),
                }
            ],
            "isError": False,
        }
    payload = await mega_search(**_kwargs(arguments))
    _cache_results(arguments, payload)
    return payload


def _cache_results(arguments: dict[str, Any], payload: Any) -> None:
    try:
        from pry_mcp import search_cache

        results = payload.get("results", []) if isinstance(payload, dict) else []
        search_cache._remember(str(arguments.get("query") or ""), results)
    except Exception:
        logger.debug("mega_search_cache_write_failed", exc_info=True)


__all__ = ["PRY_MEGA_SEARCH_TOOLS", "call_mega_search_tool"]
