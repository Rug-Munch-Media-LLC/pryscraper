#!/usr/bin/env python3
"""Apply Store publication metadata to every deployed Pry actor.

Sweeps all Actor Factory presets and issues one ``PUT /v2/acts/:actorId``
per actor carrying title, description, ``isPublic: true``, its store
category, and the PAY_PER_EVENT pricing record built from the preset's
pricing events. This is the step ``apify push`` cannot do: the platform
rejects ``isPublic`` without ``categories`` (schema-validation), and
monetization requires a ``pricingInfos`` record.

Account-level prerequisites (one-time Console actions, no API exists):
  1. Accept the Apify Store Publishing Terms as the org owner.
  2. Set payout billing info (console.apify.com -> Monetization).
Until both are done every PUT answers 403/400; this script reports the
platform message verbatim per actor instead of masking it.

Usage:
    python scripts/apify-publish-metadata.py --dry-run   # print payloads
    python scripts/apify-publish-metadata.py --dry-run --export-payload P  # write pricingInfos payload
    python scripts/apify-publish-metadata.py --results P # record the sweep results.json
    python scripts/apify-publish-metadata.py             # apply all
    python scripts/apify-publish-metadata.py --only universal-scraper

Exit codes: 0 = all requested actors updated, 1 = one or more failures,
2 = prerequisite error (missing token / unknown preset).
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from actor_factory.metadata import (  # noqa: E402
    APIFY_VALID_CATEGORIES,
    build_pricing_infos,
    build_publication_payload,
    category_for,
    publish_metadata,
)
from actor_factory.presets import ALL_PRESETS  # noqa: E402


def _resolve_token() -> str:
    """Token precedence: APIFY_TOKEN env > gopass org token."""
    env = os.environ.get("APIFY_TOKEN", "").strip()
    if env:
        return env
    import shutil
    import subprocess

    gopass = shutil.which("gopass")
    if not gopass:
        print(
            "ERROR: no Apify token. Set APIFY_TOKEN (secrets manager).",
            file=sys.stderr,
        )
        raise SystemExit(2)
    proc = subprocess.run(  # noqa: S603 - resolved absolute path, fixed argv
        [gopass, "show", "-o", "rmi/infra/apify_org_token"],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    token = (proc.stdout or "").strip()
    if proc.returncode == 0 and token:
        return token
    print(
        "ERROR: no Apify token. Set APIFY_TOKEN (secrets manager).",
        file=sys.stderr,
    )
    raise SystemExit(2)


def _write_pricing_payload(names: list[str], target: str) -> int:
    """Write the deterministic ``pricingInfos`` payload for every preset to JSON."""
    payload = {n: build_pricing_infos(ALL_PRESETS[n]) for n in names}
    out = Path(target)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(f"wrote {len(payload)} pricingInfos payload(s) to {out}")
    return 0


def _write_results(path: str, results: dict[str, dict[str, object]]) -> None:
    """Record the sweep outcome (per actor) to a committed results.json."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "org": "rugmunchmedia",
        "count": len(results),
        "results": results,
    }
    out.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")


def _run_sweep(
    names: list[str], token: str, org: str
) -> tuple[int, dict[str, int], dict[str, dict[str, object]]]:
    """PUT every preset; return (failures, blockers, per-actor results)."""
    failures = 0
    blockers: dict[str, int] = {}
    results: dict[str, dict[str, object]] = {}
    for name in names:
        spec = ALL_PRESETS[name]
        ok, detail = publish_metadata(spec, token, org=org)
        results[spec.name] = {"ok": ok, "detail": detail}
        mark = "OK " if ok else "FAIL"
        print(f"[{mark}] {spec.name}: {detail}", flush=True)
        if not ok:
            failures += 1
            # Group identical account-level blockers so the operator sees
            # one action item, not 94 copies.
            key = detail.split(": ", 1)[-1][:120]
            blockers[key] = blockers.get(key, 0) + 1
    return failures, blockers, results


def _select_names(only: list[str] | None) -> tuple[list[str], list[str]]:
    """Preset names for the sweep, plus any requested names that do not exist."""
    names = sorted(ALL_PRESETS)
    if not only:
        return names, []
    wanted = {n.removeprefix("pry-") for n in only}
    known = {n.removeprefix("pry-") for n in ALL_PRESETS}
    names = [n for n in names if n.removeprefix("pry-") in wanted]
    return names, sorted(wanted - known)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--only",
        nargs="*",
        help="apply only these preset names (with or without pry- prefix)",
    )
    parser.add_argument("--dry-run", action="store_true", help="print payloads, no API calls")
    parser.add_argument("--org", default="rugmunchmedia", help="org/user owning the actors")
    parser.add_argument(
        "--export-payload",
        metavar="FILE",
        default=None,
        help="write the pricingInfos payload JSON for every preset (no API call)",
    )
    parser.add_argument(
        "--results",
        metavar="FILE",
        default=None,
        help="write per-actor sweep results.json",
    )
    args = parser.parse_args()

    names, unknown = _select_names(args.only)
    if unknown:
        print(f"ERROR: unknown preset(s): {', '.join(unknown)}", file=sys.stderr)
        return 2

    # Fail fast on mapping integrity before touching the API.
    bad = [n for n in names if category_for(n) not in APIFY_VALID_CATEGORIES]
    if bad:
        print(f"ERROR: invalid categories mapped for: {bad}", file=sys.stderr)
        return 2

    if args.export_payload:
        return _write_pricing_payload(names, args.export_payload)

    if args.dry_run:
        for name in names:
            spec = ALL_PRESETS[name]
            payload = build_publication_payload(spec)
            print(f"{spec.name}:")
            print(json.dumps(payload, indent=2)[:400])
        return 0

    failures, blockers, results = _run_sweep(names, _resolve_token(), args.org)

    if args.results:
        _write_results(args.results, results)

    if blockers:
        print("\nACCOUNT-LEVEL BLOCKERS (fix once in Console, then re-run):")
        for msg, count in sorted(blockers.items(), key=lambda kv: -kv[1]):
            print(f"  x{count}: {msg}")
    print(f"\n{len(names) - failures}/{len(names)} updated, {failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
