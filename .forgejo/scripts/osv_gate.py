#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
"""Block CI on CRITICAL/HIGH OSV advisories in uv.lock.

UNKNOWN (no categorical severity, e.g. a bare CVSS vector) is blocking: an
unclassifiable advisory must not be treated as low risk.

Accepted-risk exceptions live in docs/ops/osv-ignore.json and MUST carry a
statement and an expiry no more than 90 days out. An expired entry stops being
honoured, so the finding becomes blocking again automatically. Add an entry
ONLY for an advisory that has no fixed release anywhere — otherwise the gate
could never pass (the unfulfillable-gate defect) — and bump the pin instead.
"""

import json
import sys
from datetime import date
from pathlib import Path

BLOCKING = frozenset({"CRITICAL", "HIGH", "UNKNOWN"})
MAX_EXPIRY_DAYS = 90
IGNORE = Path(__file__).resolve().parents[2] / "docs" / "ops" / "osv-ignore.json"


def _load_allowlist() -> dict[str, dict]:
    """Accepted-risk entries keyed by advisory id; empty when the file is absent."""
    if not IGNORE.is_file():
        return {}
    data = json.loads(IGNORE.read_text(encoding="utf-8"))
    return {str(row.get("id")): row for row in data.get("advisories", [])}


def _allow_state(row: dict, today: date) -> str:
    """'active' while the exception is valid, else why it is NOT honoured."""
    try:
        expires = date.fromisoformat(str(row.get("expires_at", "")))
    except ValueError:
        return "no valid expires_at"
    if expires < today:
        return f"EXPIRED {expires}"
    if (expires - today).days > MAX_EXPIRY_DAYS:
        return f"expires_at {expires} is beyond the {MAX_EXPIRY_DAYS}-day max"
    return "active"


def main(path: str) -> int:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    allow = _load_allowlist()
    today = date.today()
    hits: list[str] = []
    accepted: list[str] = []
    seen: set[str] = set()
    counts: dict[str, int] = {}
    for result in data.get("results", []):
        for package in result.get("packages", []):
            name = (package.get("package") or {}).get("name")
            for vuln in package.get("vulnerabilities", []):
                raw = (vuln.get("database_specific") or {}).get("severity")
                sev = str(raw or "UNKNOWN").upper()
                counts[sev] = counts.get(sev, 0) + 1
                if sev not in BLOCKING:
                    continue
                vid = str(vuln.get("id"))
                row = allow.get(vid)
                if row is not None:
                    seen.add(vid)
                    state = _allow_state(row, today)
                    if state == "active" and row.get("package") in (None, name):
                        accepted.append(f"{sev} {name} {vid} (accepted to {row['expires_at']})")
                        continue
                    hits.append(f"{sev} {name} {vid} (allowlist entry NOT honoured: {state})")
                    continue
                hits.append(f"{sev} {name} {vid}")
    sys.stdout.write(f"osv severity histogram: {counts or {'NONE': 0}}\n")
    if accepted:
        sys.stdout.write("accepted-risk (docs/ops/osv-ignore.json):\n")
        for line in accepted:
            sys.stdout.write(f"  {line}\n")
    for vid in sorted(set(allow) - seen):
        sys.stdout.write(f"stale allowlist entry (advisory no longer reported): {vid}\n")
    if hits:
        sys.stdout.write("BLOCKING advisories:\n")
        for hit in hits:
            sys.stdout.write(f"  {hit}\n")
        return 1
    sys.stdout.write("gate: no CRITICAL/HIGH/UNKNOWN advisories\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "osv.json"))
