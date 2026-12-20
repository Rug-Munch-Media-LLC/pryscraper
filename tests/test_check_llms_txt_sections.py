# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""llms.txt tool-section scoping — the `###` headings the checker must ignore.

`llms.txt` uses `###` for two unrelated things: the tool catalog under
``## Tools`` (one per MCP tool) and the Install instructions ("### Docker",
"### From source"). The body check split on every ``###`` and reported the
Install headings as "not a PRY_TOOL", so the gate could never pass. These pin
the scoping: only the Tools block is a tool section, and the heading name is
not required to start with ``pry_`` (``dextools_search`` does not).
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

SAMPLE = (
    "## Install\n"
    "### Docker (self-host, recommended)\n"
    "install with docker\n"
    "\n"
    "## Tools\n"
    "### pry_scrape\n"
    "scrape a page\n"
    "### dextools_search\n"
    "search the store\n"
)


def _section_of(text: str) -> str:
    """Run the checker's scoping helper on ``text`` without a sys.path hack."""
    if str(REPO / "scripts") not in sys.path:
        sys.path.insert(0, str(REPO / "scripts"))
    module = importlib.import_module("check_llms_txt")
    return str(module._tools_section(text))


def test_install_headings_are_not_tool_sections() -> None:
    """The Install ``###`` headings live before ``## Tools`` and are excluded."""
    body = _section_of(SAMPLE)
    assert "### Docker" not in body
    assert "### From source" not in body
    assert "### pry_scrape" in body


def test_non_pry_tool_name_still_counts() -> None:
    """``dextools_search`` has no ``pry_`` prefix and must stay in the body."""
    assert "### dextools_search" in _section_of(SAMPLE)
