"""Pry - Google search engine (via Bright Data SERP API).

Google serves a JavaScript wall to a datacenter IP (measured 2026-12-21: 200
with 94 KB of JS, zero result anchors - and the same through the Webshare proxy).
The Bright Data SERP zone answers with the real results page (200, ~570 KB,
8 h3 titles), so Google is fetched through that API when a key is configured.

The page is parsed from the ``<cite>`` source lines (``https://docs.python.org
' > library > asyncio``) paired positionally with the ``<h3>`` titles. New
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
_SKIP_HOST = (
    "google.com",
    "gstatic.com",
    "support.google.com",
    "youtube.com/redirect",
)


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


def _rows_from(page: str, num_results: int) -> list[dict[str, Any]]:
    """Pair each ``<h3>`` title with the matching ``<cite>`` source URL."""
    cites = [_cite_url(_plain(c)) for c in _CITE.findall(page)]
    cites = [u for u in cites if u and not any(h in u for h in _SKIP_HOST)]
    titles = [_plain(t) for t in _H3.findall(page)]
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for title, url in zip(titles, cites, strict=False):
        if not url or url in seen:
            continue
        seen.add(url)
        rows.append({"url": url, "title": title[:200], "snippet": ""})
        if len(rows) >= num_results:
            break
    return rows


async def _fetch(query: str, num_results: int) -> str:
    key = (os.environ.get(_BD_KEY_ENV) or "").strip()
    if not key:
        return ""
    zone = (os.environ.get(_BD_ZONE_ENV) or _BD_DEFAULT_ZONE).strip()
    payload = {
        "zone": zone,
        "url": _GOOGLE.format(q=quote_plus(query), n=num_results),
        "format": "json",
    }
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(45.0)) as client:
            resp = await client.post(
                _BD_URL,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json=payload,
            )
        if resp.status_code != 200:
            logger.debug("google_bd_status", extra={"status": resp.status_code})
            return ""
        data = resp.json()
        return str(data.get("body") or "") if isinstance(data, dict) else ""
    except (httpx.HTTPError, ValueError, TypeError, OSError) as exc:
        logger.debug("google_bd_failed", extra={"error": str(exc)})
        return ""


async def search_google(query: str, num_results: int) -> list[dict[str, Any]]:
    """Google results via the Bright Data SERP zone; [] when no key/failure."""
    page = await _fetch(query, max(1, min(num_results, 20)))
    return _rows_from(page, num_results) if page else []
