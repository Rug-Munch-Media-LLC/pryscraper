"""Single tweet via the public embed JSON (no auth).

Surface: ``https://cdn.syndication.twimg.com/tweet-result?id=<id>&lang=en``
Verified from Talos 2026-10-25: HTTP 200, ~920 B ``application/json`` with
``text``, ``created_at``, ``favorite_count`` and ``user``. A soft-blocked
request answers 200 with an empty ``{}`` body, which this adapter refuses
rather than reporting a tweet with no text.
"""

from __future__ import annotations

import json
import logging
import re

import httpx

from pry.actors.x_envelope import envelope, refusal

logger = logging.getLogger(__name__)

SOURCE = "cdn.syndication.tweet-result"
URL = "https://cdn.syndication.twimg.com/tweet-result?id={tweet_id}&lang=en"
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
ID_RE = re.compile(r"^\d{1,25}$")


def _client_for(client: httpx.Client | None, timeout: float) -> tuple[httpx.Client, bool]:
    """The client to use and whether we own it (and must close it)."""
    if client is not None:
        return client, False
    return (
        httpx.Client(
            timeout=timeout,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        ),
        True,
    )


def _fetch_response(client: httpx.Client, tweet_id: str) -> httpx.Response | None:
    """GET the embed JSON; None on a transport failure (logged)."""
    try:
        return client.get(URL.format(tweet_id=tweet_id))
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        logger.warning("x_tweet_transport_failure handler=x_tweet error=%s", exc)
        return None


def _status_refusal(status: int) -> dict | None:
    """The refusal envelope for a blocked status, or None when the body is usable."""
    if status == 429:
        return refusal(SOURCE, "blocked.ratelimit", http_status=429)
    if status in (401, 403):
        return refusal(SOURCE, "blocked.auth", http_status=status)
    return None


def _parse_payload(text: str) -> dict | None:
    """The JSON object from the body, or None when it is not a JSON object."""
    try:
        payload = json.loads(text or "{}")
    except ValueError as exc:
        logger.warning("x_tweet_body_not_json handler=x_tweet error=%s", exc)
        return None
    return payload if isinstance(payload, dict) else None


def _payload_refusal(payload: dict, status: int) -> dict | None:
    """The refusal envelope for a soft-blocked/not-a-tweet body, or None."""
    if not payload:
        return refusal(
            SOURCE,
            "blocked.ratelimit",
            http_status=status,
            detail="empty JSON body (soft block observed on this surface)",
        )
    if payload.get("__typename") not in (None, "Tweet"):
        return refusal(SOURCE, "no_data", http_status=status, detail="not a tweet")
    if not payload.get("text"):
        return refusal(SOURCE, "no_data", http_status=status, detail="tweet has no text")
    return None


def _metrics(payload: dict) -> dict[str, int]:
    return {
        "likes": int(payload.get("favorite_count") or 0),
        "retweets": int(payload.get("retweet_count") or 0),
        "replies": int(payload.get("conversation_count") or 0),
        "quotes": int(payload.get("quote_count") or 0),
    }


def _success(payload: dict, tweet_id: str, status: int) -> dict:
    user = payload.get("user") or {}
    handle = user.get("screen_name") or "i"
    return envelope(
        ok=True,
        source=SOURCE,
        http_status=status,
        data={
            "id": str(payload.get("id_str") or tweet_id),
            "handle": str(user.get("screen_name") or ""),
            "author_name": str(user.get("name") or ""),
            "text": str(payload.get("text")),
            "lang": payload.get("lang"),
            "created_at": payload.get("created_at"),
            "url": f"https://x.com/{handle}/status/{tweet_id}",
            "metrics": _metrics(payload),
        },
    )


def fetch_tweet(
    tweet_id: str,
    *,
    client: httpx.Client | None = None,
    timeout: float = 20.0,
) -> dict:
    """Fetch one tweet by id, or an honest refusal envelope."""
    tweet_id = str(tweet_id or "").strip()
    if not ID_RE.match(tweet_id):
        return refusal(SOURCE, "no_data", detail="invalid tweet id")
    client, owns_client = _client_for(client, timeout)
    try:
        response = _fetch_response(client, tweet_id)
    finally:
        if owns_client:
            client.close()
    if response is None:
        return refusal(SOURCE, "blocked.challenge", detail="transport failure")
    status = response.status_code
    blocked = _status_refusal(status)
    if blocked is not None:
        return blocked
    payload = _parse_payload(response.text)
    if payload is None:
        return refusal(SOURCE, "no_data", http_status=status, detail="non-JSON body")
    bad = _payload_refusal(payload, status)
    if bad is not None:
        return bad
    return _success(payload, tweet_id, status)
