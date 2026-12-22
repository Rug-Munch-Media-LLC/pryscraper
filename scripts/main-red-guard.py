#!/usr/bin/env python3
"""main-red-guard — fail when main's head commit carries a RED required check.

WHY: 2026-12-22 main went red (supply-chain OSV on an unfixable orjson CRITICAL,
trivy-scan on the same, a stale apify-actor validate) and nothing shouted — the
failure was visible only to someone reading the commit page. ci-heartbeat proves
CI *ran*; ci-stuck-guard proves a run isn't frozen; neither asks whether main's
latest run came back RED. This one does, so the alert fires.

Required contexts come from the branch protection rule (one source of truth),
the head from the branch, the statuses from the combined commit status.
Exit 0 = no required context is red (pending/missing is printed, not failed);
1 = at least one required context is failure/error.
"""

from __future__ import annotations

import http.client
import json
import logging
import os
import re
import sys
from urllib.parse import urlparse

RED = {"failure", "error"}


def _normalise(context: str) -> str:
    """Required names carry a `` (pull_request)`` suffix; main's run says `` (push)``."""
    return re.sub(r"\s*\([^()]*\)\s*$", "", context).strip()


def _states_by_name(statuses: list[dict]) -> dict[str, list[str]]:
    """Contexts keyed by name (event suffix dropped), each with its states."""
    out: dict[str, list[str]] = {}
    for s in statuses:
        key = _normalise(str(s.get("context")))
        out.setdefault(key, []).append(str(s.get("status", "")).lower())
    return out


def _classify(states: list[str]) -> str:
    """'red' | 'green' | 'pending' for one required context."""
    if RED.intersection(states):
        return "red"
    if states and states.count("success") == len(states):
        return "green"
    return "pending"


def _split(verdicts: dict[str, str]) -> tuple[list[str], list[str]]:
    red: list[str] = []
    pending: list[str] = []
    for ctx, verdict in verdicts.items():
        if verdict == "red":
            red.append(ctx)
        elif verdict == "pending":
            pending.append(ctx)
    return red, pending


def _evaluate(required: list[str], statuses: list[dict]) -> tuple[list[str], list[str]]:
    """(red, pending) required contexts, matched by name across event suffixes."""
    by_name = _states_by_name(statuses)
    return _split({ctx: _classify(by_name.get(_normalise(ctx), [])) for ctx in required})


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"token {token}"} if token else {}


def _http_json(url: str, headers: dict[str, str]) -> object | None:
    parts = urlparse(url)
    if parts.scheme not in ("http", "https"):
        logging.warning("main-red-guard: refusing non-http URL %r", url)
        return None
    conn_cls = (
        http.client.HTTPSConnection if parts.scheme == "https" else http.client.HTTPConnection
    )
    target = parts.path + (f"?{parts.query}" if parts.query else "")
    conn = conn_cls(parts.netloc, timeout=20)
    try:
        conn.request("GET", target, headers=headers)
        return json.loads(conn.getresponse().read())
    except (OSError, ValueError, http.client.HTTPException) as exc:
        logging.warning("main-red-guard: API unreachable: %s", exc)
        print(f"::warning title=main-red-guard API unreachable::{exc}")
        return None
    finally:
        conn.close()


def _rule_for(rules: list, branch: str) -> dict | None:
    """The branch-protection rule for ``branch``, if any."""
    for rule in rules:
        if str(rule.get("branch_name", "")) == branch:
            return rule
    return None


def _fetch_required(base: str, token: str, slug: str, branch: str) -> list[str] | None:
    """Required status contexts for the branch, or None when unreadable."""
    data = _http_json(f"{base}/api/v1/repos/{slug}/branch_protections", _headers(token))
    if not isinstance(data, list):
        return None
    rule = _rule_for(data, branch)
    if rule is None:
        return []
    return [str(c) for c in (rule.get("status_check_contexts") or [])]


def _fetch_head(base: str, token: str, slug: str, branch: str) -> str:
    data = _http_json(f"{base}/api/v1/repos/{slug}/branches/{branch}", _headers(token))
    if isinstance(data, dict):
        return str((data.get("commit") or {}).get("id") or "")
    return ""


def _fetch_statuses(base: str, token: str, slug: str, sha: str) -> list[dict]:
    data = _http_json(f"{base}/api/v1/repos/{slug}/commits/{sha}/status", _headers(token))
    if isinstance(data, dict):
        return list(data.get("statuses") or [])
    return []


def _config() -> tuple[str, str, str, str] | None:
    """(base, slug, branch, token) from the environment, or None when unconfigured."""
    base = (os.getenv("API_BASE", "")).rstrip("/")
    slug = os.getenv("REPO_SLUG", "")
    if not base or not slug:
        return None
    return base, slug, os.getenv("BRANCH", "main") or "main", os.getenv("API_TOKEN", "")


def _report(branch: str, sha: str, required: list[str], red: list[str], pending: list[str]) -> int:
    for ctx in red:
        print(f"::error title=main-red-guard::{branch}@{sha[:10]} required check RED: {ctx}")
    if red:
        print(f"MAIN RED: {len(red)} required context(s) failing on {branch}@{sha[:10]}")
        return 1
    suffix = f"; pending: {pending}" if pending else ""
    green = len(required) - len(pending)
    print(f"ok: {branch}@{sha[:10]} — {green}/{len(required)} required contexts green{suffix}")
    return 0


def main() -> int:
    cfg = _config()
    if cfg is None:
        print("::warning title=main-red-guard not configured::API_BASE/REPO_SLUG unset")
        return 0
    base, slug, branch, token = cfg
    required = _fetch_required(base, token, slug, branch)
    if required is None:
        return 0
    if not required:
        print(f"ok: no required status contexts on {branch}")
        return 0
    sha = _fetch_head(base, token, slug, branch)
    if not sha:
        return 0
    red, pending = _evaluate(required, _fetch_statuses(base, token, slug, sha))
    return _report(branch, sha, required, red, pending)


if __name__ == "__main__":
    sys.exit(main())
