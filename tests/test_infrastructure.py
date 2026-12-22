# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Tests for production infrastructure (db, observability)."""

from prometheus_client import REGISTRY

from pry.core.db import _has_sqlalchemy, get_db
from pry.core.observability import track_llm_call, track_request, track_scrape


def _sample(name: str, labels: dict[str, str]) -> float:
    value = REGISTRY.get_sample_value(name, labels)
    return 0.0 if value is None else value


def test_observability_track_request() -> None:
    labels = {"method": "GET", "endpoint": "/test", "status": "success"}
    before = _sample("pry_requests_total", labels)
    with track_request("/test"):
        pass  # Should not raise
    assert _sample("pry_requests_total", labels) == before + 1


def test_observability_track_scrape() -> None:
    labels = {"method": "direct", "status": "success"}
    before = _sample("pry_scrapes_total", labels)
    with track_scrape("direct"):
        pass
    assert _sample("pry_scrapes_total", labels) == before + 1


def test_observability_track_llm() -> None:
    labels = {"provider": "openai", "model": "gpt-4o-mini"}
    before = _sample("pry_llm_calls_total", labels)
    track_llm_call("openai", "gpt-4o-mini", 0.001)
    assert _sample("pry_llm_calls_total", labels) == before + 1


def test_db_is_available() -> None:
    # Just check it doesn't crash; may be unavailable if no sqlalchemy
    db = get_db()
    if _has_sqlalchemy:
        assert db is not None
