"""Pry - Hacker News search engine (Algolia JSON API, no key).

Measured 2026-12-21: ``hn.algolia.com/api/v1/search`` answers 200 in ~0.3 s.
For developer/technical queries it surfaces discussions the general engines do
not rank, so it is a useful independent consensus vote.

Only stories that carry an external ``url`` are returned - an ask/show-HN post
with no URL has nothing to cite, and the lane only reports citable results.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote_plus

import httpx

logger = logging.getLogger(__name__)

_API = "https://hn.algolia.com/api/v1/search?query={q}&hitsPerPage={n}"
_UA = "Mozilla/5.0 (compatible; PrySearch/1.0; +https://pryscraper.com)"


def _rows(hits: Any, num_results: int) -> list[dict[str, Any]]:
    if not isinstance(hits, list):
        return []
    out: list[dict[str, Any]] = []
    for hit in hits:
        if not isinstance(hit, dict):
            continue
        url = str(hit.get("url") or "")
        if not url.startswith(("http://", "https://")):
            continue
        title = str(hit.get("title") or hit.get("story_title") or "").strip()
        points = hit.get("points")
        snippet = f"Hacker News: {points} points" if points else ""
        out.append({"url": url, "title": title[:200], "snippet": snippet})
        if len(out) >= num_results:
            break
    return out


async def search_hn(query: str, num_results: int) -> list[dict[str, Any]]:
    """Query the Algolia Hacker News index; [] on any failure."""
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(10.0),
            headers={"User-Agent": _UA, "Accept": "application/json"},
        ) as client:
            resp = await client.get(
                _API.format(q=quote_plus(query), n=max(1, min(num_results, 30)))
            )
            resp.raise_for_status()
            return _rows(resp.json().get("hits"), num_results)
    except (httpx.HTTPError, ValueError, TypeError, OSError) as exc:
        logger.debug("hn_failed", extra={"error": str(exc)})
        return []
