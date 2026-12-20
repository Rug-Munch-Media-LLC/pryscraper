"""Pry - Yahoo search engine (FlareSolverr).

Yahoo's h3 anchor titles embed a cite/URL prefix (``domainhttps://url \u203a pathTitle``).
The engine unescapes entities; megasearch's ``clean_title`` strips the prefix in
the merge. Yahoo's own chrome (scout, yimg) is filtered from the results.
"""

from __future__ import annotations

import html
import logging
import re
from typing import Any
from urllib.parse import quote_plus

from pry.engine.flaresolverr import fetch_via_flaresolverr

logger = logging.getLogger(__name__)

_TAG = re.compile(r"<[^>]+>")
_YAHOO_URL = "https://search.yahoo.com/search?p={q}"
_EXT_HOSTS = (
    r"yahoo\.com|yimg|scout\.|mojeek\.com|qwant\.com|bing\.com|"
    r"\.css|\.js|\.png|\.svg|\.ico|\.webp"
)


def _yahoo_row(href: str, title: str) -> dict[str, Any] | None:
    if re.search(_EXT_HOSTS, href):
        return None
    clean = " ".join(_TAG.sub("", html.unescape(title)).split())[:200]
    return {"url": href, "title": clean, "snippet": ""}


def _take(
    out: list[dict[str, Any]], seen: set[str], row: dict[str, Any] | None, limit: int
) -> bool:
    if row is None or row["url"] in seen:
        return False
    seen.add(row["url"])
    out.append(row)
    return len(out) >= limit


def _rows(page: str, num_results: int) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    matches = re.findall(
        r'<h3[^>]*>.*?<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', page or "", re.I | re.S
    )
    for href, title in matches:
        if _take(out, seen, _yahoo_row(href, title), num_results):
            break
    return out


async def search_yahoo(query: str, num_results: int) -> list[dict[str, Any]]:
    """Yahoo via FlareSolverr, filtering its own chrome (scout/yimg)."""
    try:
        page = await fetch_via_flaresolverr(_YAHOO_URL.format(q=quote_plus(query)))
        return _rows(page, num_results) if page else []
    except Exception as exc:  # noqa: BLE001 - never raise
        logger.debug("yahoo_search_failed", extra={"error": str(exc)})
        return []


__all__ = ["search_yahoo"]
