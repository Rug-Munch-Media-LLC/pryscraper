"""Regression tests for the 2026-12-20 megasearch accuracy fixes.

Offline: pure parsers, scoring and the rerank ladder (httpx stubbed).
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC

from __future__ import annotations

from typing import ClassVar

import pytest

from pry.engine import (
    engine_marginalia as mg,
    engine_seznam as sz,
    engine_startpage as sp,
    engine_yahoo as yh,
    mega_rerank as rr,
    mega_scoring as scoring,
    mega_search as ms,
)


def test_term_overlap_is_token_based_not_substring() -> None:
    """'sqd' must not match 'squared' (the Square D / Schneider false hit)."""
    assert scoring._term_overlap("sqd portal documentation", "Square D | Schneider Electric") == 0.0
    assert scoring._term_overlap("sqd portal", "SQD. The Onchain Data Layer") == 0.5
    assert scoring._term_overlap("ethereum transfer", "Ethereum transfers") == 1.0


def test_clean_title_strips_yahoo_url_prefix_and_entities() -> None:
    cleaned = scoring._clean_title(
        "docs.sqd.devhttps://docs.sqd.dev \u203a en \u203a portalPortal API introduction - SQD Documentation"
    )
    assert cleaned == "Portal API introduction - SQD Documentation"
    assert scoring._clean_title("sqd.devhttps://sqd.devSQD. The Onchain Data Layer") == (
        "SQD. The Onchain Data Layer"
    )
    assert scoring._clean_title("Foo &amp; Bar") == "Foo & Bar"
    assert scoring._clean_title("<b>Plain</b> title") == "Plain title"


def test_merge_prefers_clean_title_over_polluted_longest() -> None:
    grouped = {
        "yahoo": [
            {
                "url": "https://sqd.dev/",
                "title": "sqd.devhttps://sqd.devSQD. The Onchain Data Layer",
                "snippet": "",
            }
        ],
        "duckduckgo": [{"url": "https://sqd.dev/", "title": "SQD Portal API", "snippet": ""}],
    }
    ranked = ms._merge(grouped, "sqd portal")
    assert ranked[0]["title"] == "SQD. The Onchain Data Layer"
    assert "http" not in ranked[0]["title"]


def test_startpage_rows_upgrades_empty_title_and_skips_display_url() -> None:
    links = [
        ["https://docs.sqd.dev/portal", ""],
        ["https://docs.sqd.dev/portal", "https://docs.sqd.dev \u203a en \u203a portal"],
        ["https://docs.sqd.dev/portal", "Portal API introduction - SQD Documentation"],
    ]
    rows = sp._rows(links, 5)
    assert len(rows) == 1
    assert rows[0]["title"] == "Portal API introduction - SQD Documentation"


def test_seznam_rows_skip_chrome_and_display_anchors() -> None:
    page = (
        '<a href="https://asistent.seznam.cz/?q=x">Seznam AI</a>'
        '<a href="https://mapy.com/?q=x">Mapy</a>'
        '<a href="https://docs.cloud.google.com/blockchain-analytics">Ethereum Mainnet example queries</a>'
        '<a href="https://docs.cloud.google.com/blockchain-analytics">https://docs.cloud.google.com \u203a example</a>'
    )
    rows = sz._rows(page, 5)
    assert len(rows) == 1
    assert rows[0]["title"] == "Ethereum Mainnet example queries"


def test_marginalia_rows_skip_own_chrome_and_wait_page_detected() -> None:
    page = (
        '<a href="https://old-search.marginalia.nu/">old interface</a>'
        '<a href="https://en.wikipedia.org/wiki/Ethereum">Ethereum</a>'
    )
    rows = mg._rows(page, 5)
    assert [r["url"] for r in rows] == ["https://en.wikipedia.org/wiki/Ethereum"]
    assert mg._is_wait("Error Wait For A Moment The search engine is currently barraged")
    assert not mg._is_wait("<h1>ethereum - Marginalia Search</h1>")


def test_yahoo_rows_unescapes_entities() -> None:
    page = '<h3><a href="https://a.com/x">A &amp; B docs</a></h3>'
    rows = yh._rows(page, 5)
    assert rows[0]["title"] == "A & B docs"


def test_rerank_parse_and_apply_order() -> None:
    results = [{"url": "https://a"}, {"url": "https://b"}, {"url": "https://c"}]
    scores = rr._parse_scores(
        {
            "results": [
                {"index": 2, "relevance_score": 0.9},
                {"index": 0, "relevance_score": 0.1},
                {"index": 9, "relevance_score": 1},
            ]
        },
        3,
    )
    assert scores == [(2, 0.9), (0, 0.1)]
    order = rr._apply_order(results, scores)
    assert [r["url"] for r in order] == ["https://c", "https://a", "https://b"]
    assert order[0]["rerank_score"] == 0.9


class _FakeResp:
    def __init__(self, status_code: int, payload: dict | None = None) -> None:
        self.status_code = status_code
        self._payload = payload or {}

    def json(self) -> dict:
        return self._payload


class _FakeClient:
    calls: ClassVar[list[str]] = []

    def __init__(self, timeout: float = 0) -> None:
        self._timeout = timeout

    async def __aenter__(self) -> _FakeClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        self._exit = args

    async def post(
        self, url: str, headers: dict | None = None, json: dict | None = None
    ) -> _FakeResp:
        self._call = (url, headers)
        model = str((json or {}).get("model"))
        _FakeClient.calls.append(model)
        if model.endswith("8B"):
            return _FakeResp(500)
        return _FakeResp(
            200,
            {
                "results": [
                    {"index": 1, "relevance_score": 0.8},
                    {"index": 0, "relevance_score": 0.2},
                ]
            },
        )


@pytest.mark.asyncio
async def test_rerank_ladder_fails_over_8b_to_06b(monkeypatch: pytest.MonkeyPatch) -> None:
    _FakeClient.calls = []
    monkeypatch.setattr(rr, "_api_key", lambda: "test-key")
    monkeypatch.setattr(rr.httpx, "AsyncClient", _FakeClient)
    results = [{"url": "https://a", "title": "A"}, {"url": "https://b", "title": "B"}]
    order, info = await rr.rerank_results("q", results)
    assert _FakeClient.calls == ["Qwen/Qwen3-Reranker-8B", "Qwen/Qwen3-Reranker-0.6B"]
    assert info == {"applied": True, "model": "Qwen/Qwen3-Reranker-0.6B"}
    assert order is not None
    assert order[0]["url"] == "https://b"


@pytest.mark.asyncio
async def test_rerank_without_key_is_a_skip_not_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rr, "_api_key", lambda: None)
    order, info = await rr.rerank_results("q", [{"url": "https://a"}, {"url": "https://b"}])
    assert order is None
    assert info["applied"] is False
    assert "not configured" in info["reason"]


def test_clean_title_url_only_anchor_becomes_empty() -> None:
    assert (
        scoring._clean_title(
            "https://clickhouse.com \u203a docs \u203a engines \u203a table-engines \u203a mergetree-family"
        )
        == ""
    )
    assert (
        scoring._clean_title("https://stackoverflow.com \u203a ... \u203a ... \u203a how-to-view")
        == ""
    )


def test_host_bonus_prefers_official_source_in_near_tie() -> None:
    results = [
        {"url": "https://blog.example.com/rust-borrow"},
        {"url": "https://doc.rust-lang.org/book/ch04-02.html"},
    ]
    scores = [(0, 0.90), (1, 0.87)]
    order = rr._apply_order(results, scores, "Rust borrow checker official book")
    assert order[0]["url"] == "https://doc.rust-lang.org/book/ch04-02.html"
    assert rr._host_bonus("clickhouse mergetree", "https://clickhouse.com/docs") > 0
    assert rr._host_bonus("clickhouse mergetree", "https://blog.example.com/x") == 0


def test_clean_title_strips_leading_breadcrumb_without_url() -> None:
    assert "\u203a" not in scoring._clean_title(
        "\u203a UserGuideUsing the \\copy command to import data"
    )
    cleaned = scoring._clean_title(
        "\u203a OpenZeppelin \u203a o-contracts[Security Audit] ERC4626 Inflation Attack Risk"
    )
    assert cleaned == "o-contracts[Security Audit] ERC4626 Inflation Attack Risk"


def test_locale_variant_penalised_for_english_query() -> None:
    """docs.python.org/ko must rank below the English page for an English query."""
    ko = {
        "url": "https://docs.python.org/ko/3/library/asyncio.html",
        "title": "asyncio",
        "snippet": "",
    }
    en = {
        "url": "https://docs.python.org/3/library/asyncio.html",
        "title": "asyncio",
        "snippet": "",
    }
    engines = {"bing": 0}
    assert scoring.score(ko, engines, "asyncio") < scoring.score(en, engines, "asyncio")


def test_locale_variant_kept_for_matching_language_query() -> None:
    """A Korean query must not penalise the Korean page."""
    ko = {
        "url": "https://docs.python.org/ko/3/library/asyncio.html",
        "title": "asyncio",
        "snippet": "",
    }
    en = {
        "url": "https://docs.python.org/3/library/asyncio.html",
        "title": "asyncio",
        "snippet": "",
    }
    engines = {"bing": 0}
    assert scoring.score(ko, engines, "비동기") == scoring.score(en, engines, "비동기")


def test_vendor_hosts_from_query_tokens() -> None:
    assert scoring._vendor_hosts("Rust borrow checker official book") == ["doc.rust-lang.org"]
    assert scoring._vendor_hosts("python asyncio tutorial") == ["docs.python.org"]
    assert scoring._vendor_hosts("random words only") == []


def test_leg_tasks_add_vendor_site_legs_on_fast_engines() -> None:
    funcs = {"bing": object(), "google": object(), "startpage": object()}
    tasks = ms._leg_tasks("Rust borrow checker", funcs)
    base, vendor = _split_vendor(tasks)
    assert len(base) == 3
    assert sorted(t[0] for t in vendor) == ["bing", "google"]  # never startpage
    assert {t[2] for t in vendor} == {"site:doc.rust-lang.org Rust borrow checker"}


def _split_vendor(tasks: list[tuple[str, object, str]]) -> tuple[list, list]:
    vendor = [t for t in tasks if t[2].startswith("site:")]
    return [t for t in tasks if not t[2].startswith("site:")], vendor


def test_leg_tasks_plain_query_has_no_vendor_legs() -> None:
    tasks = ms._leg_tasks("random words only", {"bing": object()})
    assert [t[2] for t in tasks] == ["random words only"]


def test_official_host_gets_one_vote_bonus() -> None:
    engines = {"bing": 0}
    official = {"url": "https://doc.rust-lang.org/book/", "title": "The Book", "snippet": ""}
    third = {"url": "https://example.com/rust", "title": "The Book", "snippet": ""}
    q = "Rust borrow checker"
    assert scoring.score(official, engines, q) > scoring.score(third, engines, q)
