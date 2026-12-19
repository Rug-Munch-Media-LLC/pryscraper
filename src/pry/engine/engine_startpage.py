"""Pry - Startpage search engine (Chromium-rendered)."""

from __future__ import annotations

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
            return await page.eval_on_selector_all(
                "a[href]", "els => els.map(e => [e.href, (e.innerText||'').trim()])"
            )
        finally:
            await browser.close()


def _add(link: list[str], seen: set[str], out: list[dict[str, Any]]) -> bool:
    href, title = link
    if not isinstance(href, str) or not _external(href) or href in seen:
        return False
    seen.add(href)
    out.append({"url": href, "title": str(title)[:200], "snippet": ""})
    return True


def _rows(links: list[list[str]], num_results: int) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for link in links:
        if _add(link, seen, out) and len(out) >= num_results:
            break
    return out


async def search_startpage(query: str, num_results: int) -> list[dict[str, Any]]:
    try:
        return _rows(await _fetch_links(query), num_results)
    except Exception as exc:  # noqa: BLE001
        logger.debug("startpage_search_failed", extra={"error": str(exc)})
        return []


__all__ = ["search_startpage"]
