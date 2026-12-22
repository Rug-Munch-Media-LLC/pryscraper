"""main-red-guard evaluation: a red required context fails, a pending one does not."""

from __future__ import annotations

import importlib.util
from pathlib import Path

GUARD = Path(__file__).resolve().parent.parent / "scripts" / "main-red-guard.py"


def _guard():
    spec = importlib.util.spec_from_file_location("main_red_guard", GUARD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_red_required_context_is_flagged():
    g = _guard()
    statuses = [
        {"context": "CI / test (pull_request)", "status": "failure"},
        {"context": "CI / semgrep (pull_request)", "status": "success"},
    ]
    red, pending = g._evaluate(
        ["CI / test (pull_request)", "CI / semgrep (pull_request)"], statuses
    )
    assert red == ["CI / test (pull_request)"]
    assert pending == []


def test_pending_or_missing_required_context_is_not_red():
    g = _guard()
    statuses = [{"context": "CI / test (pull_request)", "status": "pending"}]
    red, pending = g._evaluate(
        ["CI / test (pull_request)", "CI / semgrep (pull_request)"], statuses
    )
    assert red == []
    assert pending == ["CI / test (pull_request)", "CI / semgrep (pull_request)"]


def test_all_green_required_contexts_pass_clean():
    g = _guard()
    statuses = [
        {"context": "CI / test (pull_request)", "status": "success"},
        {"context": "CI / semgrep (pull_request)", "status": "success"},
    ]
    red, pending = g._evaluate(
        ["CI / test (pull_request)", "CI / semgrep (pull_request)"], statuses
    )
    assert red == []
    assert pending == []
