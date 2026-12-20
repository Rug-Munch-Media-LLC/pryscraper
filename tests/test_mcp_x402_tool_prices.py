# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Per-tool x402 operation map: every mapped operation must exist in pricing."""

from __future__ import annotations

from pry.payments.x402.scheme.pricing.catalog import X402_PRICING
from pry_mcp.tools import PRY_TOOL_NAMES
from pry_mcp.x402_tool_prices import (
    MCP_X402_OPERATION,
    TOOL_OPERATIONS,
    operation_for_tool,
)


def test_every_mapped_operation_exists_in_pricing() -> None:
    missing = {t: op for t, op in TOOL_OPERATIONS.items() if op not in X402_PRICING}
    assert missing == {}


def test_default_operation_exists_in_pricing() -> None:
    assert MCP_X402_OPERATION in X402_PRICING


def test_unmapped_tool_falls_back_and_known_tool_maps() -> None:
    assert operation_for_tool("pry_balance") == MCP_X402_OPERATION
    assert operation_for_tool("pry_scrape") == "scrape"


def test_every_mapped_tool_is_a_real_tool() -> None:
    unknown = sorted(set(TOOL_OPERATIONS) - set(PRY_TOOL_NAMES))
    assert unknown == []
