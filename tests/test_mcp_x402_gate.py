# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Tests for the x402 gate on the MCP ``tools/call`` path (pry_mcp/x402_gate)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from starlette.requests import Request

if TYPE_CHECKING:
    import pytest

from pry_mcp import x402_gate
from pry_mcp.app_routes import _authorize


class _FakeHandler:
    """Minimal X402Handler stand-in for the gate unit tests."""

    def __init__(self, paid: bool = False) -> None:
        self.paid = paid
        self.refreshed = 0

    def refresh(self) -> None:
        self.refreshed += 1

    def is_paid(self, payment_id: str, caller_key: str = "", operation: str = "") -> bool:
        return self.paid and operation == x402_gate.MCP_X402_OPERATION

    def create_payment_required(
        self, operation: str, resource: str = "", description: str = "", multi_asset: bool = False
    ) -> tuple[dict[str, Any], dict[str, str]]:
        assert operation == x402_gate.MCP_X402_OPERATION
        body = {"x402Version": 1, "accepts": [{"scheme": "exact", "network": "eip155:8453"}]}
        return body, {"PAYMENT-REQUIRED": "eyJ4NDAyVmVyc2lvbiI6MX0=", "X-Payment-Required": "true"}


def _request(payment_id: str | None = None) -> Request:
    headers = [(b"content-type", b"application/json")]
    if payment_id is not None:
        headers.append((b"x-payment-id", payment_id.encode()))
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/mcp",
        "headers": headers,
        "client": ("203.0.113.9", 51000),
    }
    return Request(scope)


def _body(tool: str = "pry_scrape") -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": 7,
        "method": "tools/call",
        "params": {"name": tool, "arguments": {}},
    }


def _patch_handler(monkeypatch: pytest.MonkeyPatch, paid: bool) -> _FakeHandler:
    fake = _FakeHandler(paid=paid)
    monkeypatch.setattr(x402_gate, "_handler", lambda: fake)
    return fake


def test_no_payment_gets_402_with_payment_required_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_handler(monkeypatch, paid=False)
    resp = x402_gate.payment_required(_request(), _body())
    assert resp is not None
    assert resp.status_code == 402
    assert resp.headers.get("PAYMENT-REQUIRED")


def test_challenge_payload_carries_requirements(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_handler(monkeypatch, paid=False)
    resp = x402_gate.payment_required(_request(), _body())
    payload = json.loads(resp.body)
    assert payload["error"]["code"] == -32001
    data = payload["error"]["data"]
    assert data["x402Version"] == 1
    assert data["paymentRequired"]["accepts"][0]["scheme"] == "exact"


def test_payment_id_unpaid_still_402(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _patch_handler(monkeypatch, paid=False)
    resp = x402_gate.payment_required(_request("pay_123"), _body())
    assert resp is not None
    assert resp.status_code == 402
    assert fake.refreshed == 1


def test_settled_payment_id_unlocks_and_marks_scope(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_handler(monkeypatch, paid=True)
    monkeypatch.setattr("pry.payments.x402.settlement_gate.is_settled", lambda handler, pid: True)
    req = _request("pay_123")
    assert x402_gate.payment_required(req, _body()) is None
    verified = req.scope.get("x402_verified")
    assert verified
    assert verified["payment_id"] == "pay_123"
    assert verified["operation"] == x402_gate.MCP_X402_OPERATION


def test_paid_but_not_settled_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_handler(monkeypatch, paid=True)
    monkeypatch.setattr("pry.payments.x402.settlement_gate.is_settled", lambda handler, pid: False)
    resp = x402_gate.payment_required(_request("pay_123"), _body())
    assert resp is not None
    assert resp.status_code == 402


def test_authorize_uses_x402_gate_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    import pry.api.kill_switches as ks

    monkeypatch.setattr(ks, "X402_ENABLED", True)
    _patch_handler(monkeypatch, paid=False)
    # Force request_authorized to refuse so the gate branch is reached.
    monkeypatch.setattr("pry_mcp.app_routes.request_authorized", lambda scope: False)
    resp = _authorize(_request(), _body())
    assert resp is not None
    assert resp.status_code == 402


def test_authorize_keeps_401_when_x402_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    import pry.api.kill_switches as ks

    monkeypatch.setattr(ks, "X402_ENABLED", False)
    monkeypatch.setattr("pry_mcp.app_routes.request_authorized", lambda scope: False)
    resp = _authorize(_request(), _body())
    assert resp is not None
    assert resp.status_code == 401


def test_discovery_methods_never_gated(monkeypatch: pytest.MonkeyPatch) -> None:
    import pry.api.kill_switches as ks

    monkeypatch.setattr(ks, "X402_ENABLED", True)
    monkeypatch.setattr("pry_mcp.app_routes.request_authorized", lambda scope: False)
    for method in ("initialize", "tools/list", "resources/list", "ping"):
        assert _authorize(_request(), {"jsonrpc": "2.0", "id": 1, "method": method}) is None
