"""Pry - Bing News search engine (RSS; the publisher URL is unwrapped).

Measured 2026-12-21: ``bing.com/news/search?...&format=rss`` answers 200 in
~0.6 s with five items. Each ``<link>`` is a bing.com apiclick redirect that
carries the real publisher URL in its ``url`` query parameter, so the row
reports the article, not the redirector.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import parse_qs, quote_plus, urlparse

import httpx

from pry.engine.rss_feed import _items

logger = logging.getLogger(__name__)

_URL = "https://www.bing.com/news/search?q={q}&format=rss"
_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"


def _real_url(link: str) -> str:
    """The publisher URL behind a Bing apiclick redirect, else the link."""
    if "bing.com" not in link:
        return link
    target = parse_qs(urlparse(link).query).get("url") or [""]
    return target[0] or link


def _rows(xml: str, num_results: int) -> list[dict[str, Any]]:
    rows = [
        {
            "url": _real_url(it["link"]),
            "title": it["title"][:200],
            "snippet": it["description"][:500],
        }
        for it in _items(xml)
    ]
    return [r for r in rows if r["url"].startswith(("http://", "https://"))][:num_results]


async def search_bingnews(query: str, num_results: int) -> list[dict[str, Any]]:
    """Bing News RSS; [] on any failure."""
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(12.0), headers={"User-Agent": _UA}
        ) as client:
            resp = await client.get(_URL.format(q=quote_plus(query)))
            resp.raise_for_status()
            return _rows(resp.text, num_results)
    except (httpx.HTTPError, ValueError, TypeError, OSError) as exc:
        logger.debug("bingnews_failed", extra={"error": str(exc)})
        return []
