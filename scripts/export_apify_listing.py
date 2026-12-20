#!/usr/bin/env python3
"""Export the Apify Store listing for every preset actor.

Prints the exact ``PUT /v2/actors/{actorId}`` payload per actor (title,
SEO title, SEO description, category, pricing) plus a markdown table for
review, so the Store copy is reviewed from code, never hand-maintained.

Usage:
    python3 scripts/export_apify_listing.py                 # markdown table
    python3 scripts/export_apify_listing.py --json DIR      # one payload per file
    python3 scripts/export_apify_listing.py --manifest FILE # combined manifest JSON
    python3 scripts/export_apify_listing.py --only universal-scraper

Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
Licensed under MIT. See LICENSE.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from actor_factory.metadata import build_publication_payload  # noqa: E402
from actor_factory.presets import ALL_PRESETS  # noqa: E402

_HEADER = "| Actor | Store title | SEO title | Category | Price/event |"
_RULE = "|---|---|---|---|---|"


def _row(name: str, spec: object) -> str:
    payload = build_publication_payload(spec)
    price = spec.pricing_events[0].price_usd if spec.pricing_events else 0.0
    return (
        f"| `{name}` | {payload['title']} | {payload['seoTitle']} "
        f"| {payload['categories'][0]} | ${price:.4f} |"
    )


def _select_names(only: list[str] | None) -> list[str]:
    """Preset names, optionally narrowed to an --only subset (pry- prefix optional)."""
    names = sorted(ALL_PRESETS)
    if not only:
        return names
    wanted = {n.removeprefix("pry-") for n in only}
    return [n for n in names if n.removeprefix("pry-") in wanted]


def _write_json_dir(names: list[str], target: str) -> int:
    """One payload JSON per actor under `target`."""
    out = Path(target)
    out.mkdir(parents=True, exist_ok=True)
    for name in names:
        payload = build_publication_payload(ALL_PRESETS[name])
        (out / f"{name}.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(f"wrote {len(names)} payload(s) to {out}")
    return 0


def _write_manifest(names: list[str], target: str) -> int:
    """One combined listing manifest: every actor's PUT payload keyed by preset."""
    m = {n: build_publication_payload(ALL_PRESETS[n]) for n in names}
    out = Path(target)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(m, indent=2, sort_keys=True) + "\n")
    print(f"wrote {len(m)} actor(s) to {out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Export the Apify Store listing for every actor.")
    ap.add_argument("--json", metavar="DIR", default=None, help="write one payload JSON per actor")
    ap.add_argument(
        "--manifest", metavar="FILE", default=None, help="write one combined payload manifest"
    )
    ap.add_argument("--only", nargs="*", default=None, help="subset (with or without pry- prefix)")
    args = ap.parse_args()

    names = _select_names(args.only)
    if not names:
        print("ERROR: no preset matched --only", file=sys.stderr)
        return 2

    if args.json:
        return _write_json_dir(names, args.json)
    if args.manifest:
        return _write_manifest(names, args.manifest)

    print(_HEADER)
    print(_RULE)
    for name in names:
        print(_row(name, ALL_PRESETS[name]))
    print(f"\n{len(names)} actor(s) - PUT https://api.apify.com/v2/actors/rugmunchmedia~<name>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
