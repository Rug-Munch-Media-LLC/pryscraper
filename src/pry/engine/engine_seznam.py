"""Pry - Seznam search engine (FlareSolverr, anchors carry their own text).

Measured 2026-12-20: the result page's anchors have clean titles and a second
"display URL" anchor per result (text is the URL/breadcrumb). The parser now
reads anchor text, skips Seznam chrome (seznam.cz, o-seznam.cz, mapy.com,
assets), skips URL-like display anchors, and dedupes by href.
"""

from __future__ import annotations

import html
import logging
import re
from typing import Any
from urllib.parse import quote_plus

from pry.engine.flaresolverr import fetch_via_flaresolverr

logger = logging.getLogger(__name__)

_SEZNAM_URL = "https://search.seznam.cz/?q={q}"
_TAG = re.compile(r"<[^>]+>")
_ANCHOR = re.compile(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_SKIP = re.compile(
    r"seznam\.cz|o-seznam\.cz|mapy\.com|firma\.cz|firmy\.cz|\.css|\.js|\.png|\.svg|\.ico|\.webp|\.woff",
    re.I,
)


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


async def search_seznam(query: str, num_results: int) -> list[dict[str, Any]]:
    try:
        page = await fetch_via_flaresolverr(_SEZNAM_URL.format(q=quote_plus(query)))
        return _rows(page, num_results) if page else []
    except Exception as exc:  # noqa: BLE001 - never raise
        logger.debug("seznam_search_failed", extra={"error": str(exc)})
        return []


__all__ = ["search_seznam"]
