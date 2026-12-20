"""Pry - Marginalia search engine (HTTP + polite wait retry + FlareSolverr).

Measured 2026-12-20: after a burst Marginalia answers a 200 "Wait For A Moment"
bot-barrage interstitial (a few KB). After ~5 s the real results page arrives
(310 KB, 114 anchors). The parser now reads every external anchor's text and
skips any URL containing "marginalia" (old-search, about, github, discord,
crawler-ips are all Marginalia's own chrome).
"""

from __future__ import annotations

import asyncio
import html
import logging
import os
import re
from typing import Any
from urllib.parse import quote_plus

import httpx

from pry.engine.flaresolverr import fetch_via_flaresolverr

logger = logging.getLogger(__name__)

_URL = "https://search.marginalia.nu/search?query={q}"
_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/126.0.0.0 Safari/537.36"
)
_TAG = re.compile(r"<[^>]+>")
_ANCHOR = re.compile(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_SKIP = re.compile(r"marginalia", re.I)
_WAIT_MARKERS = ("Wait For A Moment", "Wait A Moment", "barraged by queries")
_WAIT_S = float(os.environ.get("PRY_MARGINALIA_WAIT_S", "5.0"))


def _is_wait(page: str) -> bool:
    return any(marker in page for marker in _WAIT_MARKERS)


async def _http(url: str) -> str:
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(15.0), headers={"User-Agent": _UA}, follow_redirects=True
        ) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                return resp.text
    except Exception as exc:  # noqa: BLE001
        logger.debug("marginalia_http_failed", extra={"error": str(exc)})
    return ""


async def _fetch_with_wait(url: str) -> str:
    page = await _http(url)
    if page and not _is_wait(page):
        return page
    if not page:
        return ""
    await asyncio.sleep(_WAIT_S)
    page = await _http(url)
    if _is_wait(page):
        return ""
    return page


async def _page(query: str) -> str:
    url = _URL.format(q=quote_plus(query))
    page = await _fetch_with_wait(url)
    if page:
        return page
    flare = await fetch_via_flaresolverr(url)  # contract: never raises, returns ""
    if flare and not _is_wait(flare):
        return flare
    return await _http(url)


def _anchor_row(href: str, inner: str) -> dict[str, Any] | None:
    url = html.unescape(href).strip()
    title = " ".join(_TAG.sub("", html.unescape(inner)).split())[:200]
    if not title or _SKIP.search(url):
        return None
    if title.startswith("http") or "\u203a" in title:
        return None
    return {"url": url, "title": title, "snippet": ""}


def _take(
    out: list[dict[str, Any]], seen: set[str], row: dict[str, Any] | None, limit: int
) -> bool:
    if row is None or row["url"] in seen:
        return False
    seen.add(row["url"])
    out.append(row)
    return len(out) >= limit


def _rows(page: str, num_results: int) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for href, inner in _ANCHOR.findall(page or ""):
        if _take(out, seen, _anchor_row(href, inner), num_results):
            break
    return out


async def search_marginalia(query: str, num_results: int) -> list[dict[str, Any]]:
    try:
        page = await _page(query)
        return _rows(page, num_results) if page else []
    except Exception as exc:  # noqa: BLE001
        logger.debug("marginalia_search_failed", extra={"error": str(exc)})
        return []


__all__ = ["search_marginalia"]
