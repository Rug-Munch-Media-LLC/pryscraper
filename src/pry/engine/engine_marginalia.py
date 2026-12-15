"""Pry - Marginalia search engine (direct HTTP, FlareSolverr fallback)."""

from __future__ import annotations

import html
import logging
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
_SKIP = re.compile(r"marginalia|about\.marginalia-search|github\.com/MarginaliaSearch", re.I)
_ANCHOR = re.compile(r'<h2[^>]*>\s*<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.I | re.S)


async def _page(query: str) -> str:
    url = _URL.format(q=quote_plus(query))
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(15.0), headers={"User-Agent": _UA}
        ) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                return resp.text
    except Exception as exc:  # noqa: BLE001
        logger.debug("marginalia_http_fallback", extra={"error": str(exc)})
    return await fetch_via_flaresolverr(url)


def _rows(page: str, num_results: int) -> list[dict[str, Any]]:
    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for href, title in _ANCHOR.findall(page):
        url = html.unescape(href)
        if _SKIP.search(url) or url in seen:
            continue
        seen.add(url)
        out.append(
            {"url": url, "title": _TAG.sub("", html.unescape(title)).strip()[:200], "snippet": ""}
        )
        if len(out) >= num_results:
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
