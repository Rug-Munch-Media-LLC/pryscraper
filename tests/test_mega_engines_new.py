"""Tests for the 2026-12-21 replacement engines (google via Bright Data, mwmbl, hn)."""

from __future__ import annotations

from typing import Any

from pry.engine import engine_google as g, engine_hn as hn, engine_mwmbl as mw


def test_mwmbl_rows_join_fragments() -> None:
    payload: list[dict[str, Any]] = [
        {
            "url": "https://docs.python.org/3/library/asyncio.html",
            "title": [
                {"value": "asyncio", "is_bold": True},
                {"value": " - Async I/O", "is_bold": False},
            ],
            "extract": [{"value": "A library", "is_bold": False}],
            "source": "mwmbl",
        },
        {"url": "not-a-url", "title": [{"value": "x"}], "extract": []},
    ]
    rows = mw._rows(payload, 10)
    assert len(rows) == 1
    assert rows[0]["title"] == "asyncio - Async I/O"
    assert rows[0]["snippet"] == "A library"


def test_hn_rows_keep_only_external_urls() -> None:
    hits: list[dict[str, Any]] = [
        {"url": "https://example.com/a", "title": "A", "points": 42},
        {"url": None, "title": "Ask HN", "points": 10},
        {"url": "https://example.com/b", "title": "B", "points": 0},
    ]
    rows = hn._rows(hits, 10)
    assert [r["url"] for r in rows] == ["https://example.com/a", "https://example.com/b"]
    assert rows[0]["snippet"] == "Hacker News: 42 points"


def test_google_parse_pairs_h3_and_cite() -> None:
    page = (
        "<h3>asyncio - Asynchronous I/O</h3>"
        "<cite>https://docs.python.org \u203a library \u203a asyncio</cite>"
        "<h3>Real Python</h3>"
        "<cite>https://realpython.com \u203a async-io-python</cite>"
    )
    rows = g._rows_from(page, 10)
    assert rows[0] == {
        "url": "https://docs.python.org/library/asyncio",
        "title": "asyncio - Asynchronous I/O",
        "snippet": "",
    }
    assert rows[1]["url"] == "https://realpython.com/async-io-python"


def test_google_skips_google_hosts() -> None:
    page = "<h3>X</h3><cite>https://support.google.com \u203a websearch</cite>"
    assert g._rows_from(page, 10) == []


def test_engine_deadlines_are_bounded() -> None:
    from pry.engine import mega_search as ms

    for name, deadline in ms.ENGINE_DEADLINE.items():
        assert deadline <= ms.PER_ENGINE_TIMEOUT + 12  # seznam/yahoo opt-in 30s max
        assert ms._deadline_for(name, ms.PER_ENGINE_TIMEOUT) <= deadline
    assert ms._deadline_for("missing", ms.PER_ENGINE_TIMEOUT) == ms.PER_ENGINE_TIMEOUT


def test_default_engines_eight_without_dead_qwant() -> None:
    from pry.engine import mega_scoring as sc

    assert len(sc.DEFAULT_ENGINES) == 8
    assert "qwant" not in sc.DEFAULT_ENGINES
    assert "google" in sc.DEFAULT_ENGINES


def test_no_default_engine_launches_a_browser() -> None:
    """The OOM guard (2026-12-23): a default search must not spawn Chromium.

    Each browser engine launched its OWN headless Chromium per call, so one
    default search spawned two browsers — 33 processes, 569 MB anon of a
    1024 MB unit cap — and two concurrent searches OOM-killed mcp-bridge-pry.
    They are opt-in only; a default leg must be an HTTP engine.
    """
    from pry.engine import mega_scoring as sc

    browser_engines = {"startpage", "mojeek"}
    assert browser_engines.isdisjoint(sc.DEFAULT_ENGINES), (
        "a default engine launches Chromium — it must be opt-in only"
    )
    assert browser_engines.issubset(sc.ENGINE_WEIGHTS), (
        "opt-in engines must stay registered, not deleted"
    )


_RSS = """<rss><channel>
<item><title>How to use asyncio</title><link>http://www.bing.com/news/apiclick.aspx?ref=FexRss&amp;url=https%3a%2f%2fwww.infoworld.com%2fa.html</link><description>desc one</description></item>
<item><title>Second</title><link>https://example.org/b</link><description>desc two</description></item>
</channel></rss>"""


def test_bingnews_unwraps_publisher_url() -> None:
    from pry.engine import engine_bingnews as bn

    rows = bn._rows(_RSS, 10)
    assert rows[0]["url"] == "https://www.infoworld.com/a.html"
    assert rows[0]["title"] == "How to use asyncio"
    assert rows[1]["url"] == "https://example.org/b"


def test_gnews_rows_keep_links() -> None:
    from pry.engine import engine_gnews as gn

    rows = gn._rows(_RSS, 1)
    assert len(rows) == 1
    assert rows[0]["url"].startswith("http")


def test_news_topic_selects_news_engines() -> None:
    from pry.engine import mega_scoring as sc, mega_search as ms

    assert ms._chosen_engines(ms.SearchOptions(topic="news")) == sc.NEWS_ENGINES
    web = ms._chosen_engines(ms.SearchOptions())
    # the count is READ from the constant, never a literal: a hardcoded 10 is
    # the same drift that let the browser engines stay in the default set.
    assert len(web) == len(sc.DEFAULT_ENGINES)
    assert all(ms._engine_func(n) is not None for n in set(web) | set(sc.NEWS_ENGINES))
