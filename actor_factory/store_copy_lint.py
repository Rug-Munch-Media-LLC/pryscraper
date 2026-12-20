# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Store listing-copy + README heading lint.

Split out of ``linter.py`` (one module, one public entry point):

- the 10 flagship ``_OVERRIDES`` must honour the Apify-recommended listing
  lengths (title/seoTitle 40-50, seoDescription 140-156);
- generated READMEs must use H2/H3 only (no H4+) and carry at least one H2.

``lint_store_copy`` returns a list of findings; empty = clean.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from actor_factory.store_listing import _OVERRIDES, build_listing

if TYPE_CHECKING:
    from actor_factory.spec import ActorSpec

# docs.apify.com/actors/publishing - recommended field ranges.
_LISTING_RANGES = (
    ("title", 40, 50),
    ("seoTitle", 40, 50),
    ("seoDescription", 140, 156),
)


def _listing_findings(spec: ActorSpec) -> list[str]:
    """Flagship override copy outside the recommended listing lengths."""
    if spec.name not in _OVERRIDES:
        return []
    listing = build_listing(spec)
    out: list[str] = []
    for key, lo, hi in _LISTING_RANGES:
        length = len(listing[key])
        if not lo <= length <= hi:
            out.append(f"listing {key} length {length} outside recommended {lo}-{hi} chars")
    return out


def _heading_findings(readme: str) -> list[str]:
    """README heading depth: H2/H3 only, and at least one H2."""
    out: list[str] = []
    deep = [ln for ln in readme.split("\n") if re.match(r"^#{4,6}\s", ln)]
    if deep:
        out.append(
            f"README has {len(deep)} heading(s) deeper than H3 - use H2/H3 only "
            f"(first: {deep[0][:60]!r})"
        )
    if not re.search(r"^##\s", readme, flags=re.MULTILINE):
        out.append("README has no H2 heading - the Store TOC needs H2/H3")
    return out


def lint_store_copy(spec: ActorSpec | None = None, readme: str | None = None) -> list[str]:
    """Listing-copy + README heading findings for one actor.

    Either argument may be omitted: ``lint_actor`` judges the spec alone,
    ``lint_generated`` passes the rendered README for the heading check.
    """
    findings = _listing_findings(spec) if spec is not None else []
    if readme is not None:
        findings += _heading_findings(readme)
    return findings
