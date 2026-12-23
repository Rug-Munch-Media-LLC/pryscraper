"""Mega search scoring - how strongly one engine's hit counts.

Separated from the fan-out and the merge because these are pure functions over
rows: they have no I/O, no deadline, and no knowledge of which engines are
online. Keeping them here means the ranking can be tested without launching
browsers, and the fan-out module stays about concurrency only.

Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
Licensed under MIT. See LICENSE.
"""

from __future__ import annotations

import html as _html
import re
from typing import Any

from pry.engine.url_key import url_key

Result = dict[str, Any]

#: Trust weight per engine. A hit found by a high-weight engine outranks the same
#: hit found only by a low-weight one when agreement is otherwise equal.
ENGINE_WEIGHTS: dict[str, float] = {
    "searxng": 1.30,
    "google": 1.25,
    "duckduckgo": 1.15,
    "bing": 1.10,
    "startpage": 1.08,
    "mojeek": 1.05,
    "seznam": 1.00,
    "wikipedia": 0.98,
    "yahoo": 0.95,
    "hackernews": 0.93,
    "qwant": 0.90,
    "marginalia": 0.85,
    "mwmbl": 0.85,
    "bingnews": 1.00,
    "gnews": 1.00,
}

#: News sources, asked when ``SearchOptions.topic == "news"`` instead of the
#: web engines. Kept out of the web default so a technical query is not diluted
#: by headlines (Tavily exposes the same selector as ``topic``).
NEWS_ENGINES: tuple[str, ...] = ("gnews", "bingnews")

#: The eight engines the lane asks by default. qwant is DataDome-blocked and
#: yahoo/marginalia exceed the fan-out budget (measured 2026-12-21), so they are
#: registered for opt-in (options.engines) but not in the default set.
#:
#: startpage and mojeek are OPT-IN ONLY (measured 2026-12-23, live cgroup):
#: each launches its OWN headless Chromium per call (they do not use
#: browser_pool), so ONE default search spawned two browsers — 33 processes,
#: 569 MB anon of a 1024 MB unit cap — and two concurrent searches OOM-killed
#: mcp-bridge-pry. Under the 10-engine fan-out both legs also hit the 16.2 s
#: per-engine deadline and returned 0 rows (standalone they answer in 8.7 s),
#: so they cost the whole memory budget and the whole latency budget for
#: nothing. Ask for them explicitly when a caller wants their consensus vote.
DEFAULT_ENGINES: tuple[str, ...] = (
    "google",
    "searxng",
    "bing",
    "duckduckgo",
    "seznam",
    "wikipedia",
    "hackernews",
    "mwmbl",
)

#: How many engines must return the SAME url for it to count as agreement.
MIN_CONSENSUS = 2

#: Host each engine calls, so a response can name the lane that answered.
ENGINE_HOSTS: dict[str, str] = {
    "searxng": "localhost",
    "duckduckgo": "html.duckduckgo.com",
    "bing": "www.bing.com",
    "startpage": "www.startpage.com",
    "mojeek": "www.mojeek.com",
    "seznam": "search.seznam.cz",
    "wikipedia": "en.wikipedia.org",
    "yahoo": "search.yahoo.com",
    "marginalia": "search.marginalia.nu",
    "qwant": "api.qwant.com",
    "google": "api.brightdata.com",
    "hackernews": "hn.algolia.com",
    "mwmbl": "api.mwmbl.org",
    "bingnews": "www.bing.com",
    "gnews": "news.google.com",
}

_WORD_RE = re.compile(r"[a-z0-9]+")
_TAG_RE = re.compile(r"<[^>]+>")
#: Yahoo-style title prefix: ``<domain>https://<url> \u203a en \u203a portal<Title>`` -
#: the URL stops at the first uppercase character after the host so the real
#: title stays, while lowercase breadcrumb segments (``\u203a en``) are consumed.
_URL_PREFIX = re.compile(r"^.*?https?://[^\s\u203aA-Z]+(?:\s*\u203a\s*[a-z0-9._-]+)*\s*", re.S)
#: A locale path segment (``/ko/``, ``/ja/``, ``/es/3.8/``) in a result URL.
_LOCALE_SEG = re.compile(
    r"/(?:ar|cs|da|de|el|es|fa|fi|fr|he|hi|hu|id|it|ja|ko|nl|no|pl|pt|ro|ru|sk|sv|th|tr|uk|vi|zh)"
    r"(?:[-_][a-z]+)?/"
)
#: Vendor token -> its official docs host. A query naming a vendor also asks the
#: fast engines for ``site:<host>``, so the official page is IN the pool: measured
#: 2026-12-21 the pool lacked doc.rust-lang.org / docs.docker.com / docs.github.com
#: for their own topics, and no rerank can rank a page that was never returned.
VENDOR_HOSTS: dict[str, str] = {
    "rust": "doc.rust-lang.org",
    "docker": "docs.docker.com",
    "github": "docs.github.com",
    "python": "docs.python.org",
    "postgres": "postgresql.org",
    "postgresql": "postgresql.org",
    "clickhouse": "clickhouse.com",
    "fastapi": "fastapi.tiangolo.com",
    "openzeppelin": "docs.openzeppelin.com",
    "qdrant": "qdrant.tech",
    "sqd": "docs.sqd.dev",
    "siliconflow": "siliconflow.com",
}


def _vendor_hosts(query: str) -> list[str]:
    """Official hosts named by the query's tokens (deduped, in token order)."""
    tokens = _tokens(query)
    seen: list[str] = []
    for token in sorted(tokens):
        host = VENDOR_HOSTS.get(token)
        if host and host not in seen:
            seen.append(host)
    return seen


#: How much a non-English locale variant loses against an English query.
_LOCALE_PENALTY = 0.6


def _tokens(text: str) -> set[str]:
    return set(_WORD_RE.findall(str(text).lower()))


def _word_matches(term: str, word: str) -> bool:
    if word.startswith(term):
        return True
    return len(word) >= 4 and term.startswith(word)


def _stem_match(term: str, hay: set[str]) -> bool:
    if len(term) < 4:
        return False
    return any(_word_matches(term, word) for word in hay)


def _term_hit(term: str, hay: set[str]) -> bool:
    if term in hay:
        return True
    return _stem_match(term, hay)


def _term_overlap(query: str, *fields: str) -> float:
    """Fraction of the query's meaningful tokens present in ``fields``.

    TOKEN match, never substring: measured 2026-12-20, the old rule
    ``t in haystack`` let ``"sqd"`` match ``"squared"`` and ranked
    "Square D | Schneider Electric" for an SQD query. Tokens of three
    characters or fewer count as exact tokens; tokens of four or more match a
    stem by prefix on either side (``transfer`` <-> ``transfers``).
    """
    terms = list(dict.fromkeys(t for t in _tokens(query) if len(t) > 2))
    if not terms:
        return 0.0
    hay = _tokens(" ".join(fields))
    if not hay:
        return 0.0
    hits = sum(1 for term in terms if _term_hit(term, hay))
    return hits / len(terms)


def _strip_url_prefix(text: str) -> str:
    if "http" not in text:
        return text
    match = _URL_PREFIX.match(text)
    if match:
        return text[match.end() :].strip()
    return text


def _strip_breadcrumb(text: str) -> str:
    if "\u203a" not in text:
        return text
    tail = text.rsplit("\u203a", 1)[1].strip()
    if tail:
        return tail
    return text


def _clean_title(text: str) -> str:
    """One clean title: no markup, no HTML entities, no URL/domain prefix.

    Measured shapes this normalises (2026-12-20):
      ``sqd.devhttps://sqd.devSQD. The Onchain Data Layer``
          -> ``SQD. The Onchain Data Layer``
      ``docs.sqd.devhttps://docs.sqd.dev \u203a en \u203a portalPortal API introduction``
          -> ``Portal API introduction ...``
    An anchor whose text is ONLY a display URL (``https://host \u203a a \u203a b``)
    becomes empty so the merge keeps another engine's real title for that URL.
    """
    cleaned = _TAG_RE.sub("", _html.unescape(str(text or "")))
    cleaned = " ".join(cleaned.split())
    cleaned = _strip_url_prefix(cleaned)
    cleaned = _strip_breadcrumb(cleaned)
    return cleaned[:200]


def _official_bonus(url: str, query: str) -> float:
    """One consensus vote for a vendor's own docs host when the query names it.

    Measured 2026-12-21: on "Rust borrow checker official book" the pool held
    rustc-dev-guide but not the Book, and the reranker put two O'Reilly paywall
    pages in the top three. The vendor host is the answer for its own topic, so
    it gets the same weight as one independent engine agreeing.
    """
    host = _host(url)
    return 1.0 if any(host == v or host.endswith("." + v) for v in _vendor_hosts(query)) else 0.0


def _host(url: str) -> str:
    match = re.match(r"https?://([^/:?#]+)", str(url), re.I)
    return match.group(1).lower() if match else ""


def _locale_penalty(url: str, query: str) -> float:
    """Penalty for a non-English locale variant when the query is ASCII.

    Measured 2026-12-21: an English query ranked docs.python.org/ko, /ja and
    /es above the English page because the reranker saw translated titles of
    the SAME page. An English query prefers the English page; a query with
    non-ASCII characters is not penalised at all.
    """
    if any(ord(ch) > 127 for ch in str(query)):
        return 0.0
    return _LOCALE_PENALTY if _LOCALE_SEG.search(str(url)) else 0.0


def score(entry: Result, engines: dict[str, int], query: str) -> float:
    """Rank one merged result.

    Signals, summed:
      * the summed weight of every engine that returned it - the consensus value
        that makes this lane worth running;
      * a small bonus for appearing high in a result list;
      * query-term overlap with the title and snippet, which keeps a
        high-consensus but off-topic hit from outranking a precise one;
      * minus a locale penalty for a translated page under an English query.
    """
    weight = sum(ENGINE_WEIGHTS.get(e, 0.8) for e in engines)
    overlap = _term_overlap(query, str(entry.get("title") or ""), str(entry.get("snippet") or ""))
    url = str(entry.get("url") or "")
    locale = _locale_penalty(url, query)
    return (
        weight + 0.5 / (1 + min(engines.values())) + overlap - locale + _official_bonus(url, query)
    )


def _agreeing(grouped: dict[str, list[Result]]) -> int:
    """How many distinct URLs were returned by MIN_CONSENSUS or more engines."""
    seen: dict[str, int] = {}
    for rows in grouped.values():
        for row in rows:
            key = url_key(str(row["url"]))
            seen[key] = seen.get(key, 0) + 1
    return sum(1 for count in seen.values() if count >= MIN_CONSENSUS)


__all__ = [
    "DEFAULT_ENGINES",
    "ENGINE_HOSTS",
    "ENGINE_WEIGHTS",
    "MIN_CONSENSUS",
    "Result",
    "score",
]
