"""The search cache path must be writable in the read-only MCP container."""

from __future__ import annotations

import importlib
from typing import TYPE_CHECKING

from pry_mcp import search_cache

if TYPE_CHECKING:
    import pytest


def _path_with(monkeypatch: pytest.MonkeyPatch, **env: str):
    for name in ("PRY_SEARCH_CACHE_PATH", "PRY_DATA_DIR"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return importlib.reload(search_cache)._DB_PATH


def test_default_path_is_under_pry_data_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    assert str(_path_with(monkeypatch, PRY_DATA_DIR="/tmp")) == "/tmp/search_cache.sqlite"


def test_explicit_path_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    got = _path_with(monkeypatch, PRY_DATA_DIR="/tmp", PRY_SEARCH_CACHE_PATH="/data/c.sqlite")
    assert str(got) == "/data/c.sqlite"


def test_roundtrip_in_tmp(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    _path_with(monkeypatch, PRY_SEARCH_CACHE_PATH=str(tmp_path / "c.sqlite"))
    assert (
        search_cache._remember("q", [{"url": "https://e.com", "title": "T", "snippet": "S"}]) == 1
    )
    assert search_cache._search("T")[0]["url"] == "https://e.com"
