# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE
"""Regression: a job that judges a DIFF needs full git history.

2026-12-23: `structure-gate` (a REQUIRED check) failed in 87 s on every PR:

    quality-gate: BLOCKING — base 'origin/main' does not resolve in
    /workspace/RugMunchMedia/pryscraper; the change cannot be judged
    (UNKNOWN is never a pass)

`quality_gate.py`'s base IS `origin/main` — computed on the fly, no baseline
file — so a shallow clone (actions/checkout's default `fetch-depth: 1`) cannot
resolve it and the gate exits 2. The gates never ran; the check was red for a
reason that had nothing to do with the change under review.

This test fails FAST and LOUD on the same mistake: any job whose steps mention a
base-relative command must check out with `fetch-depth: 0`.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

_WORKFLOW = Path(__file__).resolve().parents[1] / ".forgejo" / "workflows" / "ci.yml"

#: A step that judges the DIFF against the base branch, not the whole tree.
_BASE_RELATIVE = (
    "quality_gate.py",
    "origin/main",
    "--compare-branch",
)


def _jobs() -> dict[str, dict]:
    data = yaml.safe_load(_WORKFLOW.read_text(encoding="utf-8"))
    return data["jobs"]


def _steps_text(job: dict) -> str:
    return "\n".join(str(step.get("run") or "") for step in job.get("steps") or [])


def _checkout(job: dict) -> dict | None:
    for step in job.get("steps") or []:
        if "actions/checkout" in str(step.get("uses") or ""):
            return step
    return None


def _needs_base(job: dict) -> bool:
    text = _steps_text(job)
    return any(token in text for token in _BASE_RELATIVE)


def _has_full_history(job: dict) -> bool:
    step = _checkout(job)
    if step is None:
        return False
    with_block = step.get("with") or {}
    return int(with_block.get("fetch-depth", 1)) == 0


def test_base_relative_jobs_check_out_full_history() -> None:
    """Every job that judges a diff against origin/main must fetch full history."""
    offenders = [
        name for name, job in _jobs().items() if _needs_base(job) and not _has_full_history(job)
    ]
    assert not offenders, (
        "these jobs judge a diff against origin/main but check out shallow "
        f"(fetch-depth != 0), so the gate exits 2 instead of running: {offenders}"
    )


def test_the_guard_fires_on_a_planted_defect() -> None:
    """The rule is not vacuous: a shallow base-relative job is caught."""
    planted = {
        "steps": [
            {"uses": "actions/checkout@v4"},
            {"run": "python3 scripts/quality_gate.py --repo ."},
        ]
    }
    assert _needs_base(planted)
    assert not _has_full_history(planted)


def test_the_guard_passes_a_correct_job() -> None:
    """And it accepts the fixed shape."""
    fixed = {
        "steps": [
            {"uses": "actions/checkout@v4", "with": {"fetch-depth": 0}},
            {"run": "python3 scripts/quality_gate.py --repo ."},
        ]
    }
    assert _needs_base(fixed)
    assert _has_full_history(fixed)


def test_structure_gate_is_full_history() -> None:
    """The specific required check that was red: structure-gate."""
    job = _jobs()["structure-gate"]
    assert re.search(r"quality_gate\.py", _steps_text(job))
    assert _has_full_history(job), "structure-gate must fetch full history"
