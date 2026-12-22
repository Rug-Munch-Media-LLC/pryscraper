"""osv_gate allowlist contract: honour an active exception, refuse a stale one.

The gate blocks main when a CRITICAL/HIGH/UNKNOWN advisory has no fix at all —
it can never pass, which is the unfulfillable-gate defect. docs/ops/osv-ignore.json
exists for exactly that case and its entries must expire.
"""

from __future__ import annotations

import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

GATE = Path(__file__).resolve().parent.parent / ".forgejo" / "scripts" / "osv_gate.py"


def _gate():
    spec = importlib.util.spec_from_file_location("osv_gate", GATE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _scan(tmp_path):
    data = {
        "results": [
            {
                "packages": [
                    {
                        "package": {"name": "pkg", "version": "1.0"},
                        "vulnerabilities": [
                            {"id": "GHSA-test-0001", "database_specific": {"severity": "HIGH"}}
                        ],
                    }
                ]
            }
        ]
    }
    path = tmp_path / "osv.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path)


def _allow(tmp_path, expires: str):
    path = tmp_path / "ignore.json"
    path.write_text(
        json.dumps(
            {
                "advisories": [
                    {
                        "id": "GHSA-test-0001",
                        "package": "pkg",
                        "statement": "test",
                        "expires_at": expires,
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    return path


def test_unlisted_blocking_advisory_fails(tmp_path):
    gate = _gate()
    gate.IGNORE = tmp_path / "missing.json"
    assert gate.main(_scan(tmp_path)) == 1


def test_active_allowlist_entry_is_honoured(tmp_path):
    gate = _gate()
    gate.IGNORE = _allow(tmp_path, (date.today() + timedelta(days=30)).isoformat())
    assert gate.main(_scan(tmp_path)) == 0


def test_expired_allowlist_entry_blocks_again(tmp_path):
    gate = _gate()
    gate.IGNORE = _allow(tmp_path, (date.today() - timedelta(days=1)).isoformat())
    assert gate.main(_scan(tmp_path)) == 1


def test_allowlist_expiry_beyond_90_days_is_not_honoured(tmp_path):
    gate = _gate()
    gate.IGNORE = _allow(tmp_path, (date.today() + timedelta(days=120)).isoformat())
    assert gate.main(_scan(tmp_path)) == 1
