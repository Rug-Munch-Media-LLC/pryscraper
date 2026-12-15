"""Pry - Wikipedia search API engine."""

from __future__ import annotations

import html
import logging
import re
from typing import Any
from urllib.parse import quote

import httpx

logger = logging.getLogger(__name__)

_API = "https://en.wikipedia.org/w/api.php"
_TAG = re.compile(r"<[^>]+>")


async def _request(query: str, num_results: int) -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
        resp = await client.get(
            _API,
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": max(1, min(num_results, 20)),
                "format": "json",
                "utf8": 1,
            },
            headers={"User-Agent": "PrySearch/1.0 (search; contact admin@rugmunch.io)"},
        )
        resp.raise_for_status()
        return (resp.json().get("query") or {}).get("search") or []


def _rows(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in items:
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        rows.append(
            {
                "url": "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_")),
                "title": title,
                "snippet": _TAG.sub("", html.unescape(str(item.get("snippet") or "")))[:500],
            }
        )
    return rows


async def search_wikipedia(query: str, num_results: int) -> list[dict[str, Any]]:
    try:
        return _rows(await _request(query, num_results))
    except Exception as exc:  # noqa: BLE001
        logger.debug("wikipedia_search_failed", extra={"error": str(exc)})
        return []


__all__ = ["search_wikipedia"]
