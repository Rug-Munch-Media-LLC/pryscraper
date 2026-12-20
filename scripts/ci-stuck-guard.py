#!/usr/bin/env python3
"""ci-stuck-guard — fail when a Forgejo Actions run is STUCK.

WHY: 2026-12-20 the rerun of PR #130 left 12 jobs in `running` with tasks that
had stopped after 2-3 s, and 8 jobs in `waiting` with no task at all. The run
sat `pending` for an hour and the auto-merge never fired: a silent failure.
ci-heartbeat only checks that CI *ran* in the last 24h — it cannot see a run
that started and froze.

A run is STUCK when its status is one of pending/waiting/running/blocked and it
was created more than MAX_AGE_MINUTES ago (default 60).

Env: API_BASE, API_TOKEN (optional), REPO_SLUG, MAX_AGE_MINUTES.
Exit 0 = no stuck run, 1 = stuck run(s) listed.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import urllib.request
from datetime import UTC, datetime

STUCK_STATUSES = {"pending", "waiting", "running", "blocked"}


def _age_minutes(created: str, now: datetime) -> float | None:
    if not created:
        return None
    try:
        ts = datetime.fromisoformat(created.replace("Z", "+00:00"))
    except ValueError:
        logging.debug("ci-stuck-guard: unparseable timestamp %r", created)
        return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=UTC)
    return (now - ts).total_seconds() / 60.0


def _is_stuck(run: dict, now: datetime, max_age_min: float) -> dict | None:
    status = str(run.get("status", "")).lower()
    if status not in STUCK_STATUSES:
        return None
    age = _age_minutes(str(run.get("created", "")), now)
    if age is None:
        return None
    if age <= max_age_min:
        return None
    workflow = run.get("workflow_id") or "?"
    return {
        "id": run.get("id"),
        "status": status,
        "age_min": round(age, 1),
        "workflow": workflow,
    }


def _stuck_runs(runs: list[dict], now: datetime, max_age_min: float) -> list[dict]:
    found = (_is_stuck(r, now, max_age_min) for r in runs)
    return [s for s in found if s is not None]


def _fetch_runs(base: str, token: str, slug: str) -> list[dict] | None:
    url = f"{base}/api/v1/repos/{slug}/actions/runs?limit=30"
    req = urllib.request.Request(url)  # noqa: S310
    if token:
        req.add_header("Authorization", f"token {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310
            data = json.load(resp)
    except (OSError, ValueError) as exc:
        logging.warning("ci-stuck-guard: API unreachable: %s", exc)
        print(f"::warning title=ci-stuck-guard API unreachable::{exc}")
        return None
    if isinstance(data, list):
        return data
    return data.get("workflow_runs", [])


def _report(stuck: list[dict], max_age: float) -> int:
    for s in stuck:
        print(
            f"::error title=ci-stuck-guard::run {s['id']} ({s['workflow']}) "
            f"status={s['status']} age={s['age_min']}min (> {max_age}min)"
        )
    if not stuck:
        return 0
    print(f"STUCK: {len(stuck)} run(s) older than {max_age}min still pending/running")
    return 1


def _config() -> tuple[str, str, float] | None:
    base = (os.getenv("API_BASE", "")).rstrip("/")
    slug = os.getenv("REPO_SLUG", "")
    if not base:
        return None
    if not slug:
        return None
    max_age = float(os.getenv("MAX_AGE_MINUTES") or "60")
    return base, slug, max_age


def main() -> int:
    cfg = _config()
    if cfg is None:
        print("::warning title=ci-stuck-guard not configured::API_BASE/REPO_SLUG unset")
        return 0
    base, slug, max_age = cfg
    runs = _fetch_runs(base, os.getenv("API_TOKEN", ""), slug)
    if runs is None:
        return 0
    stuck = _stuck_runs(runs, datetime.now(UTC), max_age)
    if not stuck:
        print(f"ok: no pending/running run older than {max_age}min (checked {len(runs)} runs)")
    return _report(stuck, max_age)


if __name__ == "__main__":
    sys.exit(main())
