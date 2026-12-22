#!/usr/bin/env python3
"""Live gold-query backtest for megasearch (runs inside the pry container).

Measures, per query: hit@3 (an expected host/substring appears in top-3 URLs or
titles), engines_ok count, polluted titles (titles still carrying http/\u203a =
clean_title regression), rerank model applied, latency. Exits non-zero when
hit rate < 0.7 or any polluted title is returned, so it can gate a deploy.
"""

from __future__ import annotations

import asyncio
import json
import tempfile
from pathlib import Path

from pry.engine.mega_search import mega_search

GOLD: list[tuple[str, list[str]]] = [
    ("SQD Portal documentation ethereum-mainnet stream", ["sqd.dev", "portal.sqd.dev"]),
    ("PostgreSQL COPY command documentation", ["postgresql.org"]),
    ("ClickHouse MergeTree primary key documentation", ["clickhouse.com"]),
    ("Python asyncio create_task documentation", ["docs.python.org", "pythontutorial"]),
    ("OpenZeppelin ERC4626 inflation attack", ["openzeppelin.com", "openzeppelin"]),
    ("Rust borrow checker official book", ["doc.rust-lang.org", "rust-lang.org"]),
    ("Docker compose healthcheck condition service_healthy", ["docs.docker.com"]),
    ("FastAPI dependency injection yield database session", ["fastapi.tiangolo.com"]),
    ("GitHub Actions workflow_dispatch input default", ["docs.github.com"]),
    ("Qwen3 reranker siliconflow API", ["siliconflow.com", "siliconflow"]),
]


def _polluted(title: str) -> bool:
    return bool(title) and ("http" in title or "\u203a" in title)


def _hit(top: list[dict], expects: list[str]) -> bool:
    hay = " ".join((r.get("url") or "") + " " + (r.get("title") or "") for r in top[:3]).lower()
    return any(e.lower() in hay for e in expects)


def _row(out: dict, query: str, hit: bool, bad: list[str], top: list[dict]) -> dict:
    return {
        "query": query,
        "hit3": hit,
        "engines_ok": len(out.get("engines_ok") or []),
        "engines_failed": out.get("engines_failed"),
        "rerank": out.get("rerank"),
        "elapsed_ms": out.get("elapsed_ms"),
        "polluted": bad,
        "top3": [{"url": r.get("url"), "title": r.get("title")} for r in top[:3]],
    }


def _say(out: dict, row: dict, query: str) -> None:
    rerank = out.get("rerank") or {}
    model = rerank.get("model") or rerank.get("reason")
    print(
        f"{'HIT ' if row['hit3'] else 'MISS'} engines_ok={row['engines_ok']} rerank={model} {query}",
        flush=True,
    )


async def _probe(query: str, expects: list[str]) -> tuple[dict, bool, int]:
    out = await mega_search(query, num_results=10)
    top = out.get("results") or []
    hit = _hit(top, expects)
    bad = [r["title"] for r in top if _polluted(r.get("title", ""))]
    row = _row(out, query, hit, bad, top)
    _say(out, row, query)
    return row, hit, len(bad)


async def main() -> int:
    rows: list[dict] = []
    hits = 0
    polluted = 0
    for query, expects in GOLD:
        row, hit, bad = await _probe(query, expects)
        rows.append(row)
        hits += int(hit)
        polluted += bad
    summary = {"hit_rate": hits / len(GOLD), "polluted": polluted, "rows": rows}
    print(json.dumps(summary, indent=1))
    out = Path(tempfile.gettempdir()) / "megasearch_backtest.json"
    await asyncio.to_thread(out.write_text, json.dumps(summary, indent=1))
    if summary["hit_rate"] < 0.7:
        return 1
    if polluted:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
