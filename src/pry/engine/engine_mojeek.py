"""Pry - Mojeek search engine (Altcha proof-of-work solved in Chromium).

Measured 2026-12-20: the page title is "Captcha" on arrival but the widget is
present (`.altcha` data-state=unverified). The trusted mouse click in
:mod:`pry.engine.altcha` verifies it and the page navigates; the fetch now
waits for the results anchors instead of blindly re-navigating, and the parser
captures anchor text (titles) rather than URLs alone.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.

from __future__ import annotations

import contextlib
import html as _html
import logging
import re
from typing import Any
from urllib.parse import quote_plus

from pry.core.chromium import CHROMIUM_CHANNEL, CHROMIUM_EXECUTABLE
from pry.engine.altcha import solve_altcha

logger = logging.getLogger(__name__)

_MOJEEK_URL = "https://www.mojeek.com/search?q={q}"
_SKIP = re.compile(r"mojeek\.com|\.css|\.js|\.png|\.svg|\.ico", re.I)
_TAG = re.compile(r"<[^>]+>")
_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)
_GOTO = {"wait_until": "domcontentloaded"}


def _launch_kwargs() -> dict[str, Any]:
    kwargs: dict[str, Any] = {
        "headless": True,
        "args": ["--no-sandbox", "--disable-blink-features=AutomationControlled"],
    }
    if CHROMIUM_EXECUTABLE:
        kwargs["executable_path"] = CHROMIUM_EXECUTABLE
    else:
        kwargs["channel"] = CHROMIUM_CHANNEL
    return kwargs


def _clean(inner: str) -> str:
    return " ".join(_TAG.sub("", _html.unescape(inner or "")).split())[:200]


def _ob_pairs(html: str) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for attrs, inner in re.findall(r"<a\b([^>]*)>(.*?)</a>", html or "", re.I | re.S):
        if not re.search(r'class="[^"]*\bob\b', attrs):
            continue
        match = re.search(r'href="(https?://[^"]+)"', attrs)
        if match:
            pairs.append((match.group(1), _clean(inner)))
    return pairs


def _h2_pairs(html: str) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for block in re.findall(r"<h2[^>]*>(.*?)</h2>", html or "", re.I | re.S):
        match = re.search(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', block, re.I | re.S)
        if match:
            pairs.append((match.group(1), _clean(match.group(2))))
    return pairs


def _pairs(html: str) -> list[tuple[str, str]]:
    pairs = _ob_pairs(html)
    if pairs:
        return pairs
    return _h2_pairs(html)


def _rows(html: str, num_results: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for href, title in _pairs(html):
        if _SKIP.search(href) or href in seen:
            continue
        seen.add(href)
        out.append({"url": href, "title": title, "snippet": ""})
        if len(out) >= num_results:
            break
    return out


async def _new_page(browser: Any) -> Any:
    ctx = await browser.new_context(
        user_agent=_UA, locale="en-US", viewport={"width": 1400, "height": 900}
    )
    return await ctx.new_page()


async def _content_or(page: Any, fallback: str) -> str:
    from playwright.async_api import Error as PlaywrightError

    try:
        return await page.content()
    except PlaywrightError:
        logger.debug("mojeek_content_failed")
        return fallback


async def _reload_page(page: Any, url: str, fallback: str) -> str:
    from playwright.async_api import Error as PlaywrightError

    try:
        await page.goto(url, timeout=30000, **_GOTO)
        await page.wait_for_timeout(3000)
        return await page.content()
    except PlaywrightError:
        logger.debug("mojeek_reload_failed", extra={"url": url})
        return fallback


async def _wait_results(page: Any, url: str, html: str) -> str:
    from playwright.async_api import Error as PlaywrightError

    for _ in range(8):
        with contextlib.suppress(PlaywrightError):
            await page.wait_for_load_state("domcontentloaded", timeout=2000)
        await page.wait_for_timeout(1500)
        html = await _content_or(page, html)
        if html and _rows(html, 1):
            return html
    return await _reload_page(page, url, html)


async def _fetch_html(url: str) -> str:
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(**_launch_kwargs())
        try:
            page = await _new_page(browser)
            await page.goto(url, timeout=60000, **_GOTO)
            await page.wait_for_timeout(2500)
            html = await page.content()
            if _rows(html, 1):
                return html
            if not await solve_altcha(page):
                return html
            return await _wait_results(page, url, html)
        finally:
            await browser.close()


async def search_mojeek(query: str, num_results: int) -> list[dict[str, Any]]:
    """Search Mojeek, solving its Altcha gate. Returns [] on any failure."""
    url = _MOJEEK_URL.format(q=quote_plus(query))
    try:
        page = await _fetch_html(url)
    except Exception as exc:  # noqa: BLE001 - never raise
        logger.debug("mojeek_search_failed", extra={"error": str(exc)})
        return []
    return _rows(page, num_results)


__all__ = ["search_mojeek"]
