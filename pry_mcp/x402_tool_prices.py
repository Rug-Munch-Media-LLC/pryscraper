# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Per-tool x402 operation map for MCP ``tools/call``.

Every MCP tool resolves to one X402_PRICING operation, so a payment bought for
an operation unlocks only the tools that operation funds. Tools with no
specific mapping fall back to ``mcp_tool_call`` (the flat per-call price) —
the map is an override table, not a gate: a missing entry never blocks a tool.

Public surface: ``operation_for_tool(tool)``.
"""

from __future__ import annotations

#: Fallback operation for tools without a specific mapping.
MCP_X402_OPERATION = "mcp_tool_call"

#: tool name -> X402_PRICING operation (all keys exist in X402_PRICING).
TOOL_OPERATIONS: dict[str, str] = {
    "pry_scrape": "scrape",
    "pry_crawl": "crawl",
    "pry_mega_search": "search",
    "pry_serp": "search",
    "pry_cache_search": "search",
    "pry_all_sources": "search",
    "pry_extract": "extract",
    "pry_monitor": "monitor",
    "pry_screenshot": "browser_automation",
    "pry_parse_document": "pdf_extract",
    "pry_actor_run": "browser_automation",
    "pry_template": "template_execute",
}


def operation_for_tool(tool: str) -> str:
    """The X402_PRICING operation that funds one call of ``tool``."""
    return TOOL_OPERATIONS.get(tool, MCP_X402_OPERATION)
