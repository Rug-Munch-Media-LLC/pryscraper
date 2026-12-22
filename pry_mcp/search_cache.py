"""Pry - one searchable cache for mega-search results (SQLite FTS5)."""

from __future__ import annotations

import os
import re
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

#: The cache file lives under PRY_DATA_DIR (a named volume in the API container,
#: /tmp in the read-only MCP container) - the old /var/lib/pry-mcp default was on
#: a read-only filesystem there, so pry_cache_search/stats failed with
#: TOOL_EXECUTION_FAILED (measured 2026-12-21 by the MCP backtest lane).
_DB_PATH = Path(
    os.getenv("PRY_SEARCH_CACHE_PATH")
    or str(Path(os.getenv("PRY_DATA_DIR") or "/tmp") / "search_cache.sqlite")  # noqa: S108  # nosec B108 - TMPDIR fallback
)
_LOCK = threading.Lock()


def _connect() -> sqlite3.Connection:
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(_DB_PATH), timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS docs ("
        "url TEXT PRIMARY KEY, title TEXT, snippet TEXT, engines TEXT, query TEXT, ts REAL)"
    )
    conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs_fts USING fts5(url, title, snippet)")
    return conn


def _text(row: dict[str, Any], key: str, limit: int) -> str:
    return str(row.get(key) or "")[:limit]


def _sources(row: dict[str, Any]) -> list[Any]:
    return row.get("sources") or row.get("engines") or []


def _fields(row: dict[str, Any]) -> tuple[str, str, str, str]:
    url = _text(row, "url", 1000).strip()
    return (
        url,
        _text(row, "title", 500),
        _text(row, "snippet", 2000),
        ",".join(str(e) for e in _sources(row)),
    )


def _upsert(conn: sqlite3.Connection, query: str, row: dict[str, Any], now: float) -> bool:
    url, title, snippet, engines = _fields(row)
    if not url:
        return False
    conn.execute(
        "INSERT INTO docs(url,title,snippet,engines,query,ts) VALUES(?,?,?,?,?,?) "
        "ON CONFLICT(url) DO UPDATE SET title=excluded.title, snippet=excluded.snippet, "
        "engines=excluded.engines, query=excluded.query, ts=excluded.ts",
        (url, title, snippet, engines, query[:500], now),
    )
    conn.execute("DELETE FROM docs_fts WHERE url=?", (url,))
    conn.execute("INSERT INTO docs_fts(url,title,snippet) VALUES(?,?,?)", (url, title, snippet))
    return True


def _remember(query: str, results: list[dict[str, Any]]) -> int:
    if not results:
        return 0
    now = time.time()
    with _LOCK, _connect() as conn:
        count = sum(1 for row in results if _upsert(conn, query, row, now))
    return count


def _match_expr(query: str) -> str:
    terms = re.findall(r"[A-Za-z0-9_]+", query, re.UNICODE)[:10]
    return " OR ".join(f'"{t}"*' for t in terms)


def _fts_rows(conn: sqlite3.Connection, expr: str, limit: int) -> list[tuple]:
    if not expr:
        return []
    try:
        return conn.execute(
            "SELECT d.url,d.title,d.snippet,d.engines,d.ts "
            "FROM docs_fts JOIN docs d ON d.url=docs_fts.url "
            "WHERE docs_fts MATCH ? ORDER BY bm25(docs_fts) LIMIT ?",
            (expr, limit),
        ).fetchall()
    except sqlite3.Error:
        return []


def _like_rows(conn: sqlite3.Connection, query: str, limit: int) -> list[tuple]:
    like = f"%{query[:120]}%"
    return conn.execute(
        "SELECT url,title,snippet,engines,ts FROM docs "
        "WHERE title LIKE ? OR snippet LIKE ? OR url LIKE ? ORDER BY ts DESC LIMIT ?",
        (like, like, like, limit),
    ).fetchall()


def _search(query: str, limit: int = 10) -> list[dict[str, Any]]:
    limit = max(1, min(int(limit or 10), 100))
    with _LOCK, _connect() as conn:
        rows = _fts_rows(conn, _match_expr(query), limit) or _like_rows(conn, query, limit)
    return [
        {"url": r[0], "title": r[1], "snippet": r[2], "engines": r[3], "ts": r[4]} for r in rows
    ]


def _stats() -> dict[str, Any]:
    with _LOCK, _connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM docs").fetchone()[0]
        latest = conn.execute("SELECT COALESCE(MAX(ts),0) FROM docs").fetchone()[0]
    return {"documents": int(total), "latest_ts": float(latest), "path": str(_DB_PATH)}


__all__ = []
