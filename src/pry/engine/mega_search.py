"""Mega search - fan out across every engine, merge by cross-engine consensus.

Engines run concurrently under one hard deadline and the call returns as soon as
two engines agree, so one slow or dead engine cannot hold it. Ranking is
agreement: a URL found by several independent engines outranks a lone hit.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.

from __future__ import annotations

import asyncio
import atexit
import html as _html
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

# Re-exported under the historical private names: callers and tests already use
# `mega_search._term_overlap`, and a rename would be a breaking change for a
# function that did not change, only move.
from pry.engine import (
    engine_bing,
    engine_bingnews,
    engine_gnews,
    engine_google,
    engine_hn,
    engine_marginalia,
    engine_mojeek,
    engine_mwmbl,
    engine_qwant,
    engine_seznam,
    engine_startpage,
    engine_wikipedia,
    engine_yahoo,
    web_search as ws,
)
from pry.engine.fetch_lanes import lane_table
from pry.engine.mega_scoring import (
    DEFAULT_ENGINES,
    ENGINE_HOSTS,
    NEWS_ENGINES,
    _clean_title,
    _vendor_hosts,
    score,
)
from pry.engine.url_key import url_key

logger = logging.getLogger(__name__)


# Engine -> host it calls, so the response can name the lane that answered.


_PER_ENGINE = 12
# MEASURED, not guessed (2026-11-18, inside the container, all six engines
# gathered concurrently): searxng 1.4s, duckduckgo 9.2s, seznam 11.9s,
# yahoo 12.5s, mojeek 11.1s, qwant 0.4s.
#
# The previous value was 3.0s, which is below FIVE of the six engines. Every leg
# slower than searxng was killed at the deadline and reported as "failed", so a
# six-engine consensus search silently degenerated into a searxng-only search -
# strictly worse than calling searxng directly. A budget under the engines' real
# latency does not make search faster; it makes it single-sourced.
#
# This is also the pool's hard deadline (_fan_out waits at most this long), so
# it must sit above the slowest observed leg with headroom.
#
# 2026-12-21: measured again in-container — bing 1.8s, wikipedia 0.8s, searxng
# 3.8s, startpage 16.1s, mojeek 17.8s, duckduckgo 21.3s, seznam 33.1s,
# marginalia 23.9s, yahoo 38.8s. A 30s ceiling let the slow legs dominate wall
# time (29.95s, partial:true) and blew client timeouts (the MCP bridge has ~15s).
# PER_ENGINE_DEADLINE caps each leg: a leg that has not returned is dropped as
# timed out, and the merge runs on what the fast tier produced.
PER_ENGINE_TIMEOUT = 18.0
#: Per-engine effective deadline (seconds). Engines not listed use
#: PER_ENGINE_TIMEOUT. Measured latencies above set each value with headroom.
ENGINE_DEADLINE: dict[str, float] = {
    "google": 30.0,  # Bright Data SERP round-trip ~0.9-9s
    "searxng": 10.0,
    "bing": 10.0,
    "wikipedia": 6.0,
    "hackernews": 6.0,
    "mwmbl": 8.0,
    "duckduckgo": 16.0,
    "startpage": 16.0,
    "mojeek": 16.0,
    "seznam": 30.0,
    "yahoo": 30.0,
    "marginalia": 20.0,
    "qwant": 3.0,
}


def _deadline_for(name: str, default: float) -> float:
    return min(ENGINE_DEADLINE.get(name, default), default)


# Reserved out of the budget for merge/response assembly, so wall time stays
# inside PER_ENGINE_TIMEOUT.
_RESPONSE_RESERVE = 0.05
# A leg may block its own thread (playwright, sync HTTP); a dedicated pool keeps
# that away from the event loop so the deadline is always enforceable.
#
# The pool is module-level and long-lived on purpose (a fresh pool per call
# would recreate 8 threads per search), but it MUST be shut down explicitly:
# non-daemon worker threads keep the interpreter alive after the last test or
# request, which is why the suite appeared to hang at teardown. `close_pool()`
# is called from the module-level `atexit` hook below and is safe to call twice.
_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="mega-search")

Result = dict[str, Any]
Positions = dict[str, dict[str, int]]


@dataclass(frozen=True)
class SearchOptions:
    """Per-call options (bundled to stay inside the 5-parameter ceiling)."""

    engines: tuple[str, ...] | None = None
    per_engine_timeout: float = PER_ENGINE_TIMEOUT
    rerank: bool = True
    topic: str = "web"


# Engine -> (module, attribute); explicit so a module move fails loudly here.
ENGINE_SOURCES: dict[str, tuple[Any, str]] = {
    "searxng": (ws, "_search_searxng"),
    "duckduckgo": (ws, "_search_ddg"),
    "seznam": (engine_seznam, "search_seznam"),
    "yahoo": (engine_yahoo, "search_yahoo"),
    "qwant": (engine_qwant, "search_qwant"),
    "mojeek": (engine_mojeek, "search_mojeek"),
    "bing": (engine_bing, "search_bing"),
    "startpage": (engine_startpage, "search_startpage"),
    "marginalia": (engine_marginalia, "search_marginalia"),
    "wikipedia": (engine_wikipedia, "search_wikipedia"),
    "google": (engine_google, "search_google"),
    "hackernews": (engine_hn, "search_hn"),
    "mwmbl": (engine_mwmbl, "search_mwmbl"),
    "bingnews": (engine_bingnews, "search_bingnews"),
    "gnews": (engine_gnews, "search_gnews"),
}


def _engine_func(name: str) -> Any | None:
    source = ENGINE_SOURCES.get(name)
    return getattr(source[0], source[1]) if source else None


def _run_leg(
    name: str, func: Any, query: str, timeout: float | None = None
) -> tuple[str, list[Result], int]:
    """Run one engine in its own event loop inside this thread; never raise."""
    started = time.perf_counter()
    try:
        coro = func(query, _PER_ENGINE)
        rows = [
            r
            for r in asyncio.run(asyncio.wait_for(coro, timeout or PER_ENGINE_TIMEOUT)) or []
            if r.get("url")
        ]
    except Exception as exc:  # noqa: BLE001 - one leg must not sink the rest
        logger.debug("mega_search_leg_failed", extra={"engine": name, "error": str(exc)})
        rows = []
    return name, rows, int((time.perf_counter() - started) * 1000)


def _leg_tasks(query: str, usable: dict[str, Any]) -> list[tuple[str, Any, str]]:
    """Every ``(engine, func, query)`` leg to run.

    The base legs ask each engine the query once. When the query names a vendor,
    the two fast engines are ALSO asked ``site:<official-host> <query>`` so the
    vendor's own page enters the pool - a page no engine returned can never be
    ranked, whatever the reranker thinks.
    """
    tasks = [(name, func, query) for name, func in usable.items()]
    for host in _vendor_hosts(query):
        tasks += [
            (name, usable[name], f"site:{host} {query}")
            for name in ("bing", "google")
            if name in usable
        ]
    return tasks


async def _fan_out(
    query: str,
    engines: tuple[str, ...],
    resolve: Callable[[str], Any | None] = _engine_func,
    per_engine_timeout: float = PER_ENGINE_TIMEOUT,
) -> dict[str, Any]:
    """Fan out under one hard deadline; stop as soon as two engines agree."""
    started = time.perf_counter()
    usable = {n: f for n in engines if (f := resolve(n)) is not None}
    if not usable:
        return {
            "grouped": {},
            "per_engine_ms": {},
            "pending": [],
            "elapsed_ms": 0,
            "partial": False,
        }
    loop = asyncio.get_running_loop()
    futures = {
        loop.run_in_executor(_POOL, _run_leg, n, f, query, _deadline_for(n, per_engine_timeout)): n
        for n, f in usable.items()
    }
    grouped: dict[str, list[Result]] = {}
    per_engine_ms: dict[str, int] = {}
    pending: set[Any] = set(futures)
    deadline = started + per_engine_timeout - _RESPONSE_RESERVE
    while pending:
        remaining = deadline - time.perf_counter()
        if remaining <= 0:
            break
        done, pending = await asyncio.wait(
            pending, timeout=remaining, return_when=asyncio.FIRST_COMPLETED
        )
        for future in done:
            name, rows, ms = future.result()
            grouped[name] = grouped.get(name, []) + rows
            per_engine_ms[name] = ms
        # Wait for every configured leg (bounded by the shared deadline) so a
        # fast pair of engines cannot cancel the slower independent indexes.
        # Mega-search's value is cross-engine consensus, not first-answer speed.
        if not pending:
            break
    outstanding = sorted(futures[f] for f in pending)
    consumed = int((time.perf_counter() - started) * 1000)
    for name in outstanding:
        per_engine_ms[name] = consumed
    return {
        "grouped": grouped,
        "per_engine_ms": per_engine_ms,
        "pending": outstanding,
        "elapsed_ms": consumed,
        "partial": bool(outstanding),
    }


def _row_fields(row: Result) -> tuple[str, str]:
    title = _clean_title(str(row.get("title") or ""))
    snippet = " ".join(_html.unescape(str(row.get("snippet") or "")).split())[:500]
    return title, snippet


def _absorb(entry: Result, engine: str, title: str, snippet: str) -> None:
    if len(title) > len(str(entry["title"])):
        entry["title"] = title
    if len(snippet) > len(str(entry["snippet"])):
        entry["snippet"] = snippet
    if engine not in entry["engines"]:
        entry["engines"].append(engine)


def _collect(grouped: dict[str, list[Result]]) -> tuple[dict[str, Result], Positions]:
    merged: dict[str, Result] = {}
    positions: Positions = {}
    for engine, rows in grouped.items():
        for index, row in enumerate(rows):
            if not str(row["url"]).startswith(("http://", "https://")):
                continue
            key = url_key(str(row["url"]))
            positions.setdefault(key, {}).setdefault(engine, index)
            entry = merged.setdefault(
                key, {"url": row["url"], "title": "", "snippet": "", "engines": []}
            )
            # Clean EVERY candidate before the length comparison: the merge
            # used to keep the raw longest title, so Yahoo's polluted
            # "docs.sqd.devhttps://docs.sqd.dev \u203a en \u203a portalPortal API ..."
            # beat DuckDuckGo's clean "SQD Portal API" (measured 2026-12-20).
            title, snippet = _row_fields(row)
            _absorb(entry, engine, title, snippet)
    return merged, positions


def _merge(grouped: dict[str, list[Result]], query: str) -> list[Result]:
    merged, positions = _collect(grouped)
    ranked = sorted(
        merged.values(),
        key=lambda e: (-score(e, positions[url_key(str(e["url"]))], query), e["url"]),
    )
    for entry in ranked:
        engines = positions[url_key(str(entry["url"]))]
        entry["consensus"] = len(engines)
        entry["sources"] = sorted(set(entry["engines"]))
    return ranked


def _chosen_engines(opts: SearchOptions) -> tuple[str, ...]:
    if opts.engines:
        return tuple(opts.engines)
    return NEWS_ENGINES if opts.topic == "news" else DEFAULT_ENGINES


async def _rerank_pool(query: str, results: list[Result]) -> tuple[list[Result], dict[str, Any]]:
    from pry.engine import mega_rerank  # lazy, optional lane

    pool = results[: mega_rerank.MAX_POOL]
    order, info = await mega_rerank.rerank_results(query, pool)
    if order is None:
        return results, info
    return order + results[mega_rerank.MAX_POOL :], info


def _build_response(ctx: dict[str, Any]) -> dict[str, Any]:
    chosen = ctx["chosen"]
    fan = ctx["fan"]
    ok = [name for name, rows in fan["grouped"].items() if rows]
    return {
        "results": ctx["results"][: max(1, ctx["num_results"])],
        "total": len(ctx["results"]),
        "query": ctx["query"],
        "engines": list(chosen),
        "engines_ok": ok,
        "engines_failed": [n for n in chosen if n not in ok],
        "engines_timeout": fan["pending"],
        "partial": fan["partial"],
        "elapsed_ms": fan["elapsed_ms"],
        "per_engine_ms": fan["per_engine_ms"],
        "per_engine_lane": lane_table(ENGINE_HOSTS),
        "rerank": ctx["rerank_info"],
    }


async def _live_search(
    q: str, num_results: int, opts: SearchOptions, resolve: Callable[[str], Any | None] | None
) -> dict[str, Any]:
    """Run the fan-out, merge, optional rerank, and build the response."""
    chosen = _chosen_engines(opts)
    engine_fn = resolve if resolve is not None else _engine_func
    fan = await _fan_out(q, chosen, engine_fn, opts.per_engine_timeout)
    results = _merge(fan["grouped"], q)
    rerank_info: dict[str, Any] = {"applied": False, "reason": "disabled"}
    if opts.rerank:
        results, rerank_info = await _rerank_pool(q, results)
    return _build_response(
        {
            "query": q,
            "num_results": num_results,
            "chosen": chosen,
            "fan": fan,
            "results": results,
            "rerank_info": rerank_info,
        }
    )


async def mega_search(
    query: str,
    num_results: int = 10,
    *,
    options: SearchOptions | None = None,
    resolve: Callable[[str], Any | None] | None = None,
) -> dict[str, Any]:
    """Search every configured engine at once and return a consensus ranking.

    ``options.rerank`` (default on) re-scores the merged pool with
    Qwen3-Reranker-8B, failing over to Qwen3-Reranker-0.6B and finally to
    consensus order; the outcome is reported under ``rerank`` and can never
    fail the search. ``options.engines`` / ``options.per_engine_timeout``
    override the fan-out for tests or callers.

    A repeated query (same engine set, rerank flag and count) is served from the
    Redis response cache with ``cached: true`` (``PRY_REDIS_URL``); no Redis
    means no cache and the engines run every time.
    """
    q = str(query or "").strip()
    if not q:
        return {}
    opts = options if options is not None else SearchOptions()
    chosen = _chosen_engines(opts)

    async def _produce() -> dict[str, Any]:
        return await _live_search(q, num_results, opts, resolve)

    return await _cached(q, chosen, opts, num_results, _produce)


def _cache_ttl() -> int:
    """Search response TTL: PRY_SEARCH_CACHE_TTL_S, default 900 (15 min)."""
    try:
        return max(0, int(os.environ.get("PRY_SEARCH_CACHE_TTL_S") or 900))
    except (TypeError, ValueError) as exc:
        logger.debug("search_cache_ttl_invalid", extra={"error": str(exc)})
        return 900


async def _cached(
    q: str,
    chosen: tuple[str, ...],
    opts: SearchOptions,
    num_results: int,
    produce: Any,
) -> dict[str, Any]:
    """Reuse the canonical response cache (pry.core.deps.cache: LRU + Redis).

    Keyed on the query + engine set + rerank flag + count, so a rerank-on call
    can never be served a rerank-off list. ``cached`` is annotated when the hit
    came from the cache. No Redis and an in-process L1 hit still counts; a cache
    error never breaks the search (ResponseCache degrades to memory).
    """
    from pry.core.deps import cache as response_cache

    url = f"mega:{q}"
    options = {"engines": sorted(chosen), "rerank": opts.rerank, "num": num_results}
    ran = False

    async def _once() -> dict[str, Any]:
        nonlocal ran
        ran = True
        return await produce()

    response = await response_cache.fetch_or_load(url, options, _once, ttl=_cache_ttl())
    return response if ran else {**response, "cached": True}


def _close_pool() -> None:
    """Shut the shared thread pool down so the interpreter can exit.

    ``ThreadPoolExecutor`` workers are non-daemon: an idle pool keeps the
    process alive after the last test or request. That presented as the suite
    "hanging at teardown" rather than failing, because pytest finished every
    test and then waited on 8 parked threads. Idempotent -- ``atexit`` and an
    explicit caller may both run it.
    """
    if not _POOL._shutdown:
        _POOL.shutdown(wait=False, cancel_futures=True)


atexit.register(_close_pool)
