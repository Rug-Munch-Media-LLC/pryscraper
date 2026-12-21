"""Pry - Mwmbl search engine (open, community index; JSON API).

Measured 2026-12-21 from this box: the JSON API answers 200 in ~1.1 s with
real results for a technical query, while every major engine needs a browser
or a proxy. Mwmbl is an independent open index, so it adds a consensus vote no
other lane here provides.

Response shape: a JSON **list** of
``{url, title: [{value, is_bold}], extract: [{value, is_bold}], source}``.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote_plus

import httpx

logger = logging.getLogger(__name__)

_API = "https://api.mwmbl.org/api/v1/search/?s={q}"
_UA = "Mozilla/5.0 (compatible; PrySearch/1.0; +https://pryscraper.com)"


def _fragments(parts: Any) -> str:
    """Join Mwmbl's ``[{value, is_bold}]`` fragments into plain text."""
    if not isinstance(parts, list):
        return ""
    return "".join(str(p.get("value") or "") for p in parts if isinstance(p, dict)).strip()


def _rows(payload: Any, num_results: int) -> list[dict[str, Any]]:
    if not isinstance(payload, list):
        return []
    out: list[dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "")
        if not url.startswith(("http://", "https://")):
            continue
        out.append(
            {
                "url": url,
                "title": _fragments(item.get("title"))[:200],
                "snippet": _fragments(item.get("extract"))[:500],
            }
        )
        if len(out) >= num_results:
            break
    return out


async def search_mwmbl(query: str, num_results: int) -> list[dict[str, Any]]:
    """Query the Mwmbl index; [] on any failure."""
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(12.0),
            headers={"User-Agent": _UA, "Accept": "application/json"},
        ) as client:
            resp = await client.get(_API.format(q=quote_plus(query)))
            resp.raise_for_status()
            return _rows(resp.json(), num_results)
    except (httpx.HTTPError, ValueError, TypeError, OSError) as exc:
        logger.debug("mwmbl_failed", extra={"error": str(exc)})
        return []
