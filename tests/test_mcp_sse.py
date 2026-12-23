"""Tests for mcp_sse.py — MCP HTTP+SSE transport server."""

from __future__ import annotations

import asyncio
import contextlib
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from pry.api.mcp_sse import (
    MCP_SSE_SESSIONS,
    MCP_SSE_TASKS,
    SESSION_TTL_SECONDS,
    _cleanup_session,
    _create_event,
    _enqueue_response,
    _get_or_create_queue,
    _new_session_id,
)


@pytest.fixture(autouse=True)
def _sse_observer_cleanup():
    """Drain SSE-global state after every test in this module.

    Guards against a leaked MCP notification observer (registered by
    `mcp_sse_endpoint` and only unregistered when the event-stream
    generator's finally block runs). A stale observer whose session has
    been cleared re-enters `_enqueue_response` -> "session not found"
    warning -> MCPLoggingHandler.emit -> observer recursion on the next
    "pry"-tree log record, hanging the full suite.
    """
    yield
    from pry_mcp import notifications as _notifications

    _notifications._mcp_notification_observers.clear()
    MCP_SSE_SESSIONS.clear()
    MCP_SSE_TASKS.clear()


def setup_method():
    MCP_SSE_SESSIONS.clear()
    MCP_SSE_TASKS.clear()


def test_new_session_id():
    sid = _new_session_id()
    assert len(sid) > 10
    assert isinstance(sid, str)


def test_create_event():
    event = _create_event("message", '{"ok":true}')
    assert "event: message" in event
    assert "data: {" in event


def test_get_or_create_queue_new():
    q = _get_or_create_queue("test_sid")
    assert q is not None
    assert "test_sid" in MCP_SSE_SESSIONS


def test_get_or_create_queue_existing():
    _get_or_create_queue("test_sid")
    q2 = _get_or_create_queue("test_sid")
    assert q2 is MCP_SSE_SESSIONS["test_sid"]


def test_enqueue_response():
    _get_or_create_queue("sid1")
    _enqueue_response("sid1", {"jsonrpc": "2.0", "result": "ok"})
    q = MCP_SSE_SESSIONS["sid1"]
    assert q.qsize() == 1


def test_enqueue_response_unknown_session():
    _enqueue_response("no_such_sid", {"result": "ok"})
    # A message for an unknown session is dropped, not queued.
    assert "no_such_sid" not in MCP_SSE_SESSIONS


def test_cleanup_session():
    """Cleanup session with a mock task."""
    _get_or_create_queue("sid_clean")
    # Loop-free stand-in for a completed task: asyncio.Future() needs a
    # current event loop, which sync tests don't have late in a full suite
    # (pytest-asyncio closes loops after each async test).
    task = MagicMock()
    task.done.return_value = True
    MCP_SSE_TASKS["sid_clean"] = task
    _cleanup_session("sid_clean")
    assert "sid_clean" not in MCP_SSE_SESSIONS


def test_cleanup_session_with_observer():
    observer = MagicMock()
    _get_or_create_queue("sid_obs")
    with patch("pry.api.mcp_sse.unregister_mcp_notification_observer") as mock_unreg:
        _cleanup_session("sid_obs", observer)
        mock_unreg.assert_called_once_with(observer)


def test_session_ttl_constant():
    assert SESSION_TTL_SECONDS > 0


@pytest.mark.asyncio
async def test_keepalive_loop_cancelled():
    """Keepalive loop exits cleanly on cancel."""
    from pry.api.mcp_sse import _get_or_create_queue, _keepalive_loop

    _get_or_create_queue("sid_ka")
    task = asyncio.create_task(_keepalive_loop("sid_ka"))
    await asyncio.sleep(0.05)
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    assert task.done()
    assert task.exception() is None


@pytest.mark.asyncio
async def test_mcp_sse_endpoint():
    """SSE endpoint produces a StreamingResponse."""
    from fastapi import Request

    from pry.api.mcp_sse import mcp_sse_endpoint

    mock_handler = MagicMock()
    mock_handler.handle_request = AsyncMock(return_value={"jsonrpc": "2.0", "result": "ok"})
    mock_request = MagicMock(spec=Request)
    mock_request.base_url = MagicMock()
    mock_request.base_url.__str__ = MagicMock(return_value="http://test")

    response = await mcp_sse_endpoint(mock_request, mock_handler)
    assert response is not None
    assert hasattr(response, "body_iterator") or hasattr(response, "media_type")

    # Consume/close the event stream so the endpoint's finally block runs
    # `_cleanup_session(session_id, observer)` and unregisters the global
    # notification observer. Leaving the generator unstarted leaks the
    # observer into `pry_mcp.notifications._mcp_notification_observers`;
    # once the session is later cleared, any subsequent "pry"-tree log
    # record re-enters the leaked observer -> `_enqueue_response` ->
    # "session not found" warning -> MCPLoggingHandler.emit -> observer
    # recursion, hanging the whole suite.
    async for _chunk in response.body_iterator:
        break
