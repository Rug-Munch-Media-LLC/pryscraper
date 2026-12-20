# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Regression: a run stuck in pending/running past the age bound must FAIL.

2026-12-20: PR #130's rerun left 12 `running` jobs (tasks stopped after 2-3 s)
and 8 `waiting` jobs; the run stayed pending for an hour and auto-merge never
fired. ci-stuck-guard.py turns that silent state into exit 1.
"""

from __future__ import annotations

import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ci-stuck-guard.py"


def _load():
    spec = importlib.util.spec_from_file_location("ci_stuck_guard", _SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_stale_pending_run_is_stuck() -> None:
    mod = _load()
    now = datetime(2026, 12, 20, 20, 30, tzinfo=UTC)
    created = (now - timedelta(minutes=61)).isoformat()
    stuck = mod._stuck_runs([{"id": 62223, "status": "pending", "created": created}], now, 60)
    assert len(stuck) == 1
    assert stuck[0]["id"] == 62223


def test_fresh_pending_run_is_not_stuck() -> None:
    mod = _load()
    now = datetime(2026, 12, 20, 20, 30, tzinfo=UTC)
    created = (now - timedelta(minutes=5)).isoformat()
    assert mod._stuck_runs([{"id": 1, "status": "pending", "created": created}], now, 60) == []


def test_completed_runs_are_never_stuck() -> None:
    mod = _load()
    now = datetime(2026, 12, 20, 20, 30, tzinfo=UTC)
    created = (now - timedelta(hours=10)).isoformat()
    runs = [{"id": 2, "status": s, "created": created} for s in ("success", "failure", "cancelled")]
    assert mod._stuck_runs(runs, now, 60) == []
