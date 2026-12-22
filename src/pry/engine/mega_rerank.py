"""Semantic rerank ladder for megasearch - Qwen3 8B, then 0.6B, then consensus.

Feasibility measured 2026-12-20 against api.siliconflow.com/v1/models with the
fleet key: the account exposes BOTH ``Qwen/Qwen3-Reranker-8B`` and
``Qwen/Qwen3-Reranker-0.6B`` (plus Qwen3-Embedding 8B/4B/0.6B). Protocol is the
Cohere shape ContextCrypto's rerank lane already uses:

    POST https://api.siliconflow.com/v1/rerank
    {model, query, documents, top_n}  ->  {results: [{index, relevance_score}]}

The ``.com`` host is the only one that accepts this key. Design rules:
  * 8B is the accuracy primary; 0.6B is the fast failover; consensus order is
    the final fallback, so the search can never go down because rerank did.
  * Every failure is named in the returned info dict; the caller keeps its
    consensus ranking when ``order`` is None.
  * Bounded pool (MAX_POOL) so a wide fan-out cannot blow the request cap.

Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
Licensed under MIT. See LICENSE.
"""

from __future__ import annotations

import logging
import os
import re
from typing import Any
from urllib.parse import urlparse

import httpx

logger = logging.getLogger(__name__)

DEFAULT_URL = "https://api.siliconflow.com/v1/rerank"
MAX_POOL = 40
MAX_DOC_CHARS = 1200
TIMEOUT_S = float(os.environ.get("PRY_MEGA_RERANK_TIMEOUT_S", "12"))
DEFAULT_MODELS = (
    "Qwen/Qwen3-Reranker-8B",
    "Qwen/Qwen3-Reranker-0.6B",
)


def _models_from_env() -> tuple[str, ...]:
    raw = os.environ.get("PRY_MEGA_RERANK_MODELS", "").strip()
    if not raw:
        return DEFAULT_MODELS
    return tuple(m.strip() for m in raw.split(",") if m.strip()) or DEFAULT_MODELS


def _api_key() -> str | None:
    key = (os.environ.get("SILICONFLOW_API_KEY") or "").strip()
    return key or None


def _score_pair(item: Any, count: int) -> tuple[int, float] | None:
    if not isinstance(item, dict):
        return None
    try:
        idx = int(item.get("index"))
        sc = float(item.get("relevance_score"))
    except (TypeError, ValueError):
        logger.debug("mega_rerank_score_pair_unparsable")
        return None
    if 0 <= idx < count:
        return (idx, sc)
    return None


def _parse_scores(data: Any, count: int) -> list[tuple[int, float]] | None:
    """``(index, relevance_score)`` pairs, valid only for indexes in range."""
    if not isinstance(data, dict):
        return None
    results = data.get("results")
    if not isinstance(results, list):
        return None
    pairs = [pair for pair in (_score_pair(item, count) for item in results) if pair]
    if not pairs:
        return None
    return pairs


def _host_bonus(query: str, url: str) -> float:
    """Small official-source prior: a >=4-char query token inside the result's host.

    Measured 2026-12-20 in the gold backtest: pure semantic rerank put O'Reilly /
    LogRocket above doc.rust-lang.org for "Rust borrow checker official book" and
    third-party blogs above docs.docker.com / docs.github.com / clickhouse.com.
    A 0.06 prior (on a 0-1 rerank score) lets the official source win near-ties
    without overriding a clearly more relevant page.
    """
    tokens = [t for t in re.findall(r"[a-z0-9]+", str(query).lower()) if len(t) >= 4]
    host = urlparse(str(url or "")).netloc.lower()
    return 0.06 if any(tok in host for tok in tokens) else 0.0


def _apply_order(
    results: list[dict[str, Any]], scores: list[tuple[int, float]], query: str = ""
) -> list[dict[str, Any]]:
    """Reorder ``results`` by score (+official-host prior), annotate, keep the rest."""
    ranked = sorted(
        scores,
        key=lambda pair: (
            -(pair[1] + _host_bonus(query, str(results[pair[0]].get("url") or ""))),
            pair[0],
        ),
    )
    out: list[dict[str, Any]] = []
    seen: set[int] = set()
    for idx, sc in ranked:
        row = dict(results[idx])
        row["rerank_score"] = round(sc, 4)
        out.append(row)
        seen.add(idx)
    out.extend(dict(row) for i, row in enumerate(results) if i not in seen)
    return out


def _doc_text(row: dict[str, Any]) -> str:
    text = f"{row.get('title') or ''}\n{row.get('snippet') or ''}".strip()[:MAX_DOC_CHARS]
    if text:
        return text
    return str(row.get("url") or "")[:MAX_DOC_CHARS]


def _documents(results: list[dict[str, Any]]) -> list[str]:
    return [_doc_text(row) for row in results]


def _models_default(models: tuple[str, ...] | None) -> tuple[str, ...]:
    if models:
        return models
    return _models_from_env()


async def _request_model(key: str, model: str, payload: dict[str, Any]) -> tuple[Any, str]:
    """POST one model; return ``(json | None, error)``. Never raises."""
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_S) as client:
            resp = await client.post(
                DEFAULT_URL,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={**payload, "model": model},
            )
        if resp.status_code != 200:
            return None, f"{model}: HTTP {resp.status_code}"
        return resp.json(), ""
    except (httpx.HTTPError, ValueError, TypeError, KeyError, OSError, RuntimeError) as exc:
        logger.debug("mega_rerank_request_failed", extra={"error": str(exc)})
        return None, f"{model}: {type(exc).__name__}"


async def _try_model(ctx: dict[str, Any], model: str) -> tuple[list[dict[str, Any]] | None, str]:
    data, err = await _request_model(ctx["key"], model, ctx["payload"])
    if err:
        return None, err
    scores = _parse_scores(data, len(ctx["docs"]))
    if scores is None:
        return None, f"{model}: unparsable reply"
    return _apply_order(ctx["results"], scores, ctx["query"]), ""


async def _rerank_models(
    ctx: dict[str, Any], candidates: tuple[str, ...]
) -> tuple[list[dict[str, Any]] | None, dict[str, Any]]:
    errors: list[str] = []
    for model in candidates:
        order, err = await _try_model(ctx, model)
        if order is not None:
            return order, {"applied": True, "model": model}
        errors.append(err)
    info = {"applied": False, "reason": "; ".join(errors)[:300]}
    logger.debug("mega_rerank_failed", extra={"errors": info["reason"]})
    return None, info


async def rerank_results(
    query: str, results: list[dict[str, Any]], *, models: tuple[str, ...] | None = None
) -> tuple[list[dict[str, Any]] | None, dict[str, Any]]:
    """Try each model in order; return ``(order | None, info)`` and never raise."""
    key = _api_key()
    if not key:
        return None, {"applied": False, "reason": "SILICONFLOW_API_KEY not configured"}
    if len(results) < 2:
        return None, {"applied": False, "reason": "fewer than 2 results"}
    docs = _documents(results)
    ctx = {
        "key": key,
        "payload": {"query": str(query)[:500], "documents": docs, "top_n": len(docs)},
        "results": results,
        "docs": docs,
        "query": str(query),
    }
    return await _rerank_models(ctx, _models_default(models))


__all__ = [
    "DEFAULT_MODELS",
    "DEFAULT_URL",
    "MAX_POOL",
    "rerank_results",
]
