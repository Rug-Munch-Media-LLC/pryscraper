"""Pry - Google News search engine (RSS, no key).

Measured 2026-12-21: ``news.google.com/rss/search`` answers 200 in ~0.4 s with
tens of items. The links are news.google.com article ids that resolve to the
publisher, so they are kept as-is (the title carries the outlet).
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote_plus

import httpx

from pry.engine.rss_feed import _items

logger = logging.getLogger(__name__)

_URL = "https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"


def _rows(xml: str, num_results: int) -> list[dict[str, Any]]:
    rows = [
        {"url": it["link"], "title": it["title"][:200], "snippet": it["description"][:500]}
        for it in _items(xml)
    ]
    return [r for r in rows if r["url"].startswith(("http://", "https://"))][:num_results]


async def search_gnews(query: str, num_results: int) -> list[dict[str, Any]]:
    """Google News RSS; [] on any failure."""
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(12.0), headers={"User-Agent": _UA}
        ) as client:
            resp = await client.get(_URL.format(q=quote_plus(query)))
            resp.raise_for_status()
            return _rows(resp.text, num_results)
    except (httpx.HTTPError, ValueError, TypeError, OSError) as exc:
        logger.debug("gnews_failed", extra={"error": str(exc)})
        return []
