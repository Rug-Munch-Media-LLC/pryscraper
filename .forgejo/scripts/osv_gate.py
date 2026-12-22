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
import logging
import sys
from datetime import date
from pathlib import Path

logger = logging.getLogger(__name__)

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
        logger.warning("osv_gate: unparseable expires_at %r", row.get("expires_at"))
        return "no valid expires_at"
    if expires < today:
        return f"EXPIRED {expires}"
    if (expires - today).days > MAX_EXPIRY_DAYS:
        return f"expires_at {expires} is beyond the {MAX_EXPIRY_DAYS}-day max"
    return "active"


def _severity(vuln: dict) -> str:
    raw = (vuln.get("database_specific") or {}).get("severity")
    return str(raw or "UNKNOWN").upper()


def _iter_vulns(data: dict):
    """Yield ``(package_name, vuln)`` for every advisory in an OSV result."""
    for result in data.get("results", []):
        for package in result.get("packages", []):
            name = (package.get("package") or {}).get("name")
            for vuln in package.get("vulnerabilities", []):
                yield name, vuln


def _is_active(row: dict, name: str, today: date) -> bool:
    """An exception is honoured only while valid AND for the right package."""
    return _allow_state(row, today) == "active" and row.get("package") in (None, name)


def _verdict(name: str, vuln: dict, allow: dict[str, dict], today: date):
    """``('accepted'|'hit', line)`` for a blocking advisory; None when it is not blocking."""
    sev = _severity(vuln)
    if sev not in BLOCKING:
        return None
    vid = str(vuln.get("id"))
    row = allow.get(vid)
    if row is None:
        return ("hit", f"{sev} {name} {vid}")
    if _is_active(row, name, today):
        return ("accepted", f"{sev} {name} {vid} (accepted to {row['expires_at']})")
    return ("hit", f"{sev} {name} {vid} (allowlist entry NOT honoured: {_allow_state(row, today)})")


def _scan(data: dict, allow: dict[str, dict], today: date):
    """Fold every advisory into (counts, accepted lines, hit lines, allowlist ids seen)."""
    counts: dict[str, int] = {}
    accepted: list[str] = []
    hits: list[str] = []
    seen: set[str] = set()
    for name, vuln in _iter_vulns(data):
        sev = _severity(vuln)
        counts[sev] = counts.get(sev, 0) + 1
        verdict = _verdict(name, vuln, allow, today)
        if verdict is None:
            continue
        if verdict[0] == "accepted":
            seen.add(str(vuln.get("id")))
            accepted.append(verdict[1])
        else:
            hits.append(verdict[1])
    return counts, accepted, hits, seen


def _emit(title: str, lines: list[str]) -> None:
    if not lines:
        return
    sys.stdout.write(f"{title}\n")
    for line in lines:
        sys.stdout.write(f"  {line}\n")


def main(path: str) -> int:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    allow = _load_allowlist()
    counts, accepted, hits, seen = _scan(data, allow, date.today())
    sys.stdout.write(f"osv severity histogram: {counts or {'NONE': 0}}\n")
    _emit("accepted-risk (docs/ops/osv-ignore.json):", accepted)
    _emit(
        "stale allowlist entries (advisory no longer reported):",
        [f"{vid} (advisory no longer reported)" for vid in sorted(set(allow) - seen)],
    )
    _emit("BLOCKING advisories:", hits)
    if hits:
        return 1
    sys.stdout.write("gate: no CRITICAL/HIGH/UNKNOWN advisories\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "osv.json"))
