"""Pry - Startpage search engine (Chromium-rendered).

Measured 2026-12-20: result anchors are ``a.result-title.result-link`` carrying
the clean title, while each URL also appears earlier as a favicon / site-title /
display-url anchor with empty or URL-like text. The fetch prefers the result-link
selector and the merge upgrades an empty title when a later anchor for the same
URL carries text.
"""

from __future__ import annotations

import html
import logging
from typing import Any
from urllib.parse import quote_plus

from pry.core.chromium import CHROMIUM_CHANNEL, CHROMIUM_EXECUTABLE

logger = logging.getLogger(__name__)

_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)
_URL = "https://www.startpage.com/sp/search?query={q}"
_SKIP = (".css", ".js", ".png", ".svg", ".ico", ".webp")


def _external(href: str) -> bool:
    blocked = any(
        host in href for host in ("startpage.com", "google.com", "gstatic.com", "bing.com")
    )
    asset = any(href.split("?", 1)[0].endswith(ext) for ext in _SKIP)
    return href.startswith("http") and not blocked and not asset


async def _fetch_links(query: str) -> list[list[str]]:
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        kwargs: dict[str, Any] = {"headless": True, "args": ["--no-sandbox"]}
        if CHROMIUM_EXECUTABLE:
            kwargs["executable_path"] = CHROMIUM_EXECUTABLE
        else:
            kwargs["channel"] = CHROMIUM_CHANNEL
        browser = await pw.chromium.launch(**kwargs)
        try:
            ctx = await browser.new_context(user_agent=_UA, locale="en-US")
            page = await ctx.new_page()
            await page.goto(
                _URL.format(q=quote_plus(query)), timeout=45000, wait_until="domcontentloaded"
            )
            await page.wait_for_timeout(5000)
            links = await page.eval_on_selector_all(
                "a.result-link[href], a.result-title[href]",
                "els => els.map(e => [e.href, (e.innerText||'').trim()])",
            )
            if links:
                return links
            return await page.eval_on_selector_all(
                "a[href]", "els => els.map(e => [e.href, (e.innerText||'').trim()])"
            )
        finally:
            await browser.close()


def _title_ok(title: str) -> bool:
    return bool(title) and not title.startswith("http") and "\u203a" not in title


def _title_rank(title: str) -> tuple[int, int]:
    return (1 if _title_ok(title) else 0, len(title))


def _better_title(current: str, candidate: str) -> str:
    if _title_rank(candidate) >= _title_rank(current):
        return candidate
    return current


def _is_link_pair(link: Any) -> bool:
    return isinstance(link, (list, tuple)) and len(link) >= 2


def _valid_href(href: Any) -> bool:
    return isinstance(href, str) and _external(href)


def _link_parts(link: Any) -> tuple[str, str] | None:
    if not _is_link_pair(link):
        return None
    href, raw_title = link[0], link[1]
    if not _valid_href(href):
        return None
    title = " ".join(html.unescape(str(raw_title or "")).split())[:200]
    return href, title


def _upsert(
    out: list[dict[str, Any]], index: dict[str, int], href: str, title: str, limit: int
) -> None:
    if href in index:
        entry = out[index[href]]
        entry["title"] = _better_title(str(entry["title"]), title)
        return
    if len(out) >= limit:
        return
    index[href] = len(out)
    out.append({"url": href, "title": title if _title_ok(title) else "", "snippet": ""})


def _rows(links: list[list[str]], num_results: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    index: dict[str, int] = {}
    for link in links or []:
        parts = _link_parts(link)
        if parts is not None:
            _upsert(out, index, parts[0], parts[1], num_results)
    return out


async def search_startpage(query: str, num_results: int) -> list[dict[str, Any]]:
    try:
        return _rows(await _fetch_links(query), num_results)
    except Exception as exc:  # noqa: BLE001
        logger.debug("startpage_search_failed", extra={"error": str(exc)})
        return []


__all__ = ["search_startpage"]
