# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Merged round-trip tables and their coverage guard."""

from __future__ import annotations

from typing import Any

from pry_mcp.tools import PRY_TOOL_NAMES

from ._tables_domain_a import DOMAIN_TOOLS_A
from ._tables_domain_b import DOMAIN_TOOLS_B
from ._tables_domain_c import DOMAIN_TOOLS_C

_DOMAIN_TOOLS: dict[str, tuple[str, tuple[str, ...], dict[str, Any]]] = {
    **DOMAIN_TOOLS_A,
    **DOMAIN_TOOLS_B,
    **DOMAIN_TOOLS_C,
}

# REST-proxy tools: name -> sample arguments. The fallback server calls the
# Pry HTTP API via httpx; tests mock httpx.AsyncClient so no network is used.
_REST_PROXY_TOOLS: dict[str, dict[str, Any]] = {
    "pry_scrape": {"url": "https://example.com"},
    "pry_crawl": {"url": "https://example.com", "max_pages": 5},
    "pry_extract": {
        "url": "https://example.com/products",
        "schema": {
            "name": "product",
            "fields": [{"name": "price", "selector": ".price", "type": "text"}],
        },
    },
    "pry_template": {
        "template_id": "amazon-product",
        "url": "https://www.amazon.com/dp/B08N5WRWNW",
    },
    "pry_search_templates": {"q": "amazon"},
    "pry_monitor": {"name": "price watch", "url": "https://example.com/pricing"},
    "pry_enrich": {"url": "https://startup.example.com"},
    "pry_parse_document": {"url": "https://example.com/spec.pdf"},
    "pry_screenshot": {"url": "https://example.com/checkout"},
    "pry_x402_pricing": {},
    "pry_balance": {"api_key": "pry_deadbeef_" + "0" * 32},
    "pry_buy_pack": {"pack_id": "starter", "confirm_spend": True},
    "pry_referrals": {"category": "proxies"},
    "pry_scrape_methods": {},
}

# Local actor-parity tools: name -> sample arguments. Executed through
# call_actor_tool with a mocked UltimateScraper (no network) - same code
# path as tests/test_mcp_actor_parity.py.
_LOCAL_ACTOR_TOOLS: dict[str, dict[str, Any]] = {
    "pry_actor_catalog": {"domain": "monitor"},
    "pry_actor_run": {"actor": "universal-scraper", "urls": ["https://example.com"]},
}

# Locally-served tools: name -> sample arguments. These answer from in-process
# state (no network, no module patch) and return a fully-formed content payload.
_LOCAL_SERVER_TOOLS: dict[str, dict[str, Any]] = {
    "pry_help": {},
}

# Cache tools answer from the local FTS5 mega-search cache (pry_mcp.search_cache)
# — no network. Added 2026-12-22 with the megasearch parity PR, which registered
# pry_cache_search / pry_cache_stats; the coverage guard below requires every
# PRY_TOOL to sit in exactly one table, so a new tool with no table is a red
# main rather than a silent gap.
_LOCAL_CACHE_TOOLS: dict[str, dict[str, Any]] = {
    "pry_cache_search": {"query": "megasearch", "limit": 5},
    "pry_cache_stats": {},
}

# Domain tools whose handler calls a SYNCHRONOUS dependency bound at import
# time; patched with a plain Mock, not AsyncMock (an AsyncMock would return an
# un-awaited coroutine). Same (module, fns, args) shape as _DOMAIN_TOOLS.
_SYNC_DOMAIN_TOOLS: dict[str, tuple[str, tuple[str, ...], dict[str, Any]]] = {
    "dextools_search": (
        "pry_mcp.tools.dextools",
        ("search_or_refusal",),
        {"query": "WETH", "limit": 5},
    ),
}

_COVERED = (
    set(_DOMAIN_TOOLS)
    | set(_REST_PROXY_TOOLS)
    | set(_LOCAL_ACTOR_TOOLS)
    | set(_LOCAL_SERVER_TOOLS)
    | set(_LOCAL_CACHE_TOOLS)
    | set(_SYNC_DOMAIN_TOOLS)
)

# Guard: the tables must cover every registered tool, or the audit is broken.
# The message names the offending tools so the next drift is self-diagnosing;
# the equality itself is not relaxed.
if set(PRY_TOOL_NAMES) != _COVERED:
    _missing = sorted(set(PRY_TOOL_NAMES) - _COVERED)
    _extra = sorted(_COVERED - set(PRY_TOOL_NAMES))
    raise AssertionError(
        f"round-trip tables do not cover every PRY_TOOLS entry: missing={_missing} extra={_extra}"
    )
