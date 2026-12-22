"""Pry - Wikipedia search engine (REST search primary, action API fallback).

Measured 2026-12-20: the legacy action=query API answered HTTP 429 from this
IP while REST ``/w/rest.php/v1/search/page`` answered 200 with the page list
(key/title/excerpt). REST is tried first; on failure the legacy endpoint is
tried once before returning [].
"""

from __future__ import annotations

import asyncio
import html
import logging
import re
from typing import Any
from urllib.parse import quote

import httpx

logger = logging.getLogger(__name__)

_REST = "https://en.wikipedia.org/w/rest.php/v1/search/page"
_API = "https://en.wikipedia.org/w/api.php"
_UA = "PrySearch/1.0 (search; contact admin@rugmunch.io)"
_TAG = re.compile(r"<[^>]+>")


def _strip(fragment: Any) -> str:
    return " ".join(_TAG.sub("", html.unescape(str(fragment or ""))).split())[:500]


def _wiki_url(key: str) -> str:
    return "https://en.wikipedia.org/wiki/" + quote(key.replace(" ", "_"))


def _wiki_row(key: str, title: str, excerpt: Any) -> dict[str, Any] | None:
    key = key.strip()
    title = (title or key).strip()
    if not key or not title:
        return None
    return {"url": _wiki_url(key), "title": title, "snippet": _strip(excerpt)}


def _rest_row(item: dict[str, Any]) -> dict[str, Any] | None:
    key = str(item.get("key") or item.get("title") or "")
    title = str(item.get("title") or "")
    return _wiki_row(key, title, item.get("excerpt"))


def _legacy_row(item: dict[str, Any]) -> dict[str, Any] | None:
    title = str(item.get("title") or "")
    return _wiki_row(title, title, item.get("snippet"))


def _rows_from(items: list[dict[str, Any]], make_row: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in items:
        row = make_row(item)
        if row is not None:
            rows.append(row)
    return rows


async def _rest(query: str, num_results: int) -> list[dict[str, Any]]:
    async with httpx.AsyncClient(timeout=httpx.Timeout(10.0)) as client:
        resp = await client.get(
            _REST,
            params={"q": query, "limit": max(1, min(num_results, 20))},
            headers={"User-Agent": _UA, "Accept": "application/json"},
        )
        resp.raise_for_status()
        pages = resp.json().get("pages") or []
    return _rows_from(pages, _rest_row)


async def _legacy(query: str, num_results: int) -> list[dict[str, Any]]:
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
            headers={"User-Agent": _UA},
        )
        resp.raise_for_status()
        items = (resp.json().get("query") or {}).get("search") or []
    return _rows_from(items, _legacy_row)


async def _leg_safe(leg: Any, query: str, num_results: int) -> list[dict[str, Any]]:
    try:
        return await leg(query, num_results)
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        logger.debug("wikipedia_search_leg_failed", extra={"error": str(exc)})
        return []


async def _try_leg(leg: Any, query: str, num_results: int) -> list[dict[str, Any]]:
    rows = await _leg_safe(leg, query, num_results)
    if rows:
        return rows
    await asyncio.sleep(0.8)
    return await _leg_safe(leg, query, num_results)


async def search_wikipedia(query: str, num_results: int) -> list[dict[str, Any]]:
    # Two tries per leg with a short pause: the API answers 429 in bursts
    # (measured 2026-12-20: REST 200 on one probe, 429 seconds later).
    for leg in (_rest, _legacy):
        rows = await _try_leg(leg, query, num_results)
        if rows:
            return rows
    return []


__all__ = ["search_wikipedia"]
