"""Pry - Google search engine (via Bright Data SERP API).

Google serves a JavaScript wall to a datacenter IP (measured 2026-12-21: 200
with 94 KB of JS, zero result anchors - and the same through the Webshare proxy).
The Bright Data SERP zone answers with the real results page (200, ~570 KB,
8 h3 titles), so Google is fetched through that API when a key is configured.

The page is parsed from the ``<cite>`` source lines (``https://docs.python.org
> library > asyncio``) paired positionally with the ``<h3>`` titles. New
Google markup wraps the target in an opaque ``/goto?url=`` token; the ``<cite>``
text carries the real URL, which is why this parser uses it.

Returns [] when ``BRIGHTDATA_SERP_KEY`` is unset or the API fails, so a missing
key degrades the lane rather than failing the search.
"""

from __future__ import annotations

import html
import logging
import os
import re
from typing import Any
from urllib.parse import quote_plus

import httpx

logger = logging.getLogger(__name__)

_BD_KEY_ENV = "BRIGHTDATA_SERP_KEY"
_BD_ZONE_ENV = "BRIGHTDATA_SERP_ZONE"
_BD_DEFAULT_ZONE = "serp_api2"
_BD_URL = "https://api.brightdata.com/request"
_GOOGLE = "https://www.google.com/search?q={q}&num={n}&hl=en"
_TAG = re.compile(r"<[^>]+>")
_H3 = re.compile(r"<h3[^>]*>(.*?)</h3>", re.I | re.S)
_CITE = re.compile(r"<cite[^>]*>(.*?)</cite>", re.I | re.S)
_SKIP_HOST = ("google.com", "gstatic.com", "support.google.com", "youtube.com/redirect")


def _cite_url(cite_text: str) -> str:
    """``https://docs.python.org > library > asyncio`` -> full URL path form."""
    parts = [p.strip() for p in cite_text.split("\u203a")]
    if not parts or not parts[0].startswith("http"):
        return ""
    host = parts[0].rstrip("/")
    path = "/".join(p.replace(" ", "") for p in parts[1:] if p)
    return f"{host}/{path}" if path else host


def _plain(text: str) -> str:
    return " ".join(html.unescape(_TAG.sub("", text)).split())


def _is_citeable(url: str) -> bool:
    return bool(url) and not any(host in url for host in _SKIP_HOST)


def _sources(page: str) -> list[str]:
    """Every ``<cite>`` source URL in page order, chrome hosts excluded."""
    urls = (_cite_url(_plain(c)) for c in _CITE.findall(page))
    return [u for u in urls if _is_citeable(u)]


def _rows_from(page: str, num_results: int) -> list[dict[str, Any]]:
    """Pair each ``<h3>`` title with the matching ``<cite>`` source URL."""
    sources = _sources(page)
    titles = [_plain(t) for t in _H3.findall(page)]
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for title, url in zip(titles, sources, strict=False):
        if url in seen:
            continue
        seen.add(url)
        rows.append({"url": url, "title": title[:200], "snippet": ""})
        if len(rows) >= num_results:
            break
    return rows


def _payload(query: str, num_results: int, zone: str) -> dict[str, Any]:
    return {
        "zone": zone,
        "url": _GOOGLE.format(q=quote_plus(query), n=num_results),
        "format": "json",
    }


def _bd_settings() -> tuple[str, str] | None:
    """``(key, zone)`` from the environment, or None when no key is set."""
    key = (os.environ.get(_BD_KEY_ENV) or "").strip()
    if not key:
        return None
    return key, (os.environ.get(_BD_ZONE_ENV) or _BD_DEFAULT_ZONE).strip()


def _body_of(resp: httpx.Response) -> str:
    """The SERP page HTML from a Bright Data response, or ''."""
    if resp.status_code != 200:
        logger.debug("google_bd_status", extra={"status": resp.status_code})
        return ""
    try:
        data = resp.json()
    except ValueError as exc:
        logger.debug("google_bd_json_invalid", extra={"error": str(exc)})
        return ""
    return str(data.get("body") or "") if isinstance(data, dict) else ""


async def _fetch(query: str, num_results: int) -> str:
    """POST the Bright Data SERP zone; the page HTML, or '' on any problem."""
    settings = _bd_settings()
    if settings is None:
        return ""
    key, zone = settings
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(45.0)) as client:
            resp = await client.post(
                _BD_URL, headers=headers, json=_payload(query, num_results, zone)
            )
    except (httpx.HTTPError, ValueError, TypeError, OSError) as exc:
        logger.debug("google_bd_failed", extra={"error": str(exc)})
        return ""
    return _body_of(resp)


async def search_google(query: str, num_results: int) -> list[dict[str, Any]]:
    """Google results via the Bright Data SERP zone; [] when no key/failure."""
    page = await _fetch(query, max(1, min(num_results, 20)))
    return _rows_from(page, num_results) if page else []
