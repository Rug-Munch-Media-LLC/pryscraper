# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""x402 gate for the MCP ``tools/call`` path.

The REST surface is gated by ``X402Middleware`` (path-based). The MCP surface
has ONE path (``/mcp``) and the method (``tools/call``) lives inside the
JSON-RPC body, so the middleware cannot classify it — the gate lives here.

Behaviour:
- a caller that already holds a valid key (or is owner/internal) never
  reaches this function — ``request_authorized`` passes them first;
- an unauthenticated ``tools/call`` gets HTTP 402 with the x402
  ``PAYMENT-REQUIRED`` header + a JSON-RPC error whose ``data`` carries the
  payment requirements (one ``mcp_tool_call`` operation, multi-asset);
- a caller presenting ``X-Payment-Id`` whose payment is verified AND settled
  for the ``mcp_tool_call`` operation is marked ``scope["x402_verified"]`` and
  allowed through (returns None).

Public surface: ``payment_required(request, body)``.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from fastapi.responses import JSONResponse

from pry_mcp.x402_tool_prices import operation_for_tool

if TYPE_CHECKING:
    from fastapi import Request

logger = logging.getLogger(__name__)


def _handler() -> Any:
    """Fresh X402Handler — shares the persisted ledger with the REST gate."""
    from pry.payments.x402 import X402Handler

    return X402Handler()


def _caller_key(request: Request) -> str:
    """Same caller binding the REST gate uses (trusted-proxy-aware client IP)."""
    try:
        from pry.payments.x402_middleware.classification import _caller_key_from_scope

        return _caller_key_from_scope(request.scope)
    except Exception:  # an unbound caller just fails the binding check
        logger.debug("x402: no caller key in scope", exc_info=True)
        return ""


def _tool_of(body: dict[str, Any]) -> str:
    """The tool name in a JSON-RPC tools/call body, or ''."""
    params = body.get("params")
    return str(params.get("name") or "") if isinstance(params, dict) else ""


def _challenge(request: Request, body: dict[str, Any]) -> JSONResponse:
    """HTTP 402 with PAYMENT-REQUIRED + a JSON-RPC error envelope carrying it."""
    tool = _tool_of(body)
    resource = f"/mcp#tool={tool}" if tool else "/mcp"
    description = f"MCP tools/call: {tool}" if tool else "MCP tools/call"
    payload, x402_headers = _handler().create_payment_required(
        operation_for_tool(tool),
        resource=resource,
        description=description,
        multi_asset=True,
    )
    content = {
        "jsonrpc": "2.0",
        "id": body.get("id"),
        "error": {
            "code": -32001,
            "message": (
                "Payment required: tools/call needs an API key or an x402 payment "
                "(X-Payment-Id from /v1/x402/pay, or pay the challenge below)"
            ),
            "data": {
                "x402Version": payload.get("x402Version"),
                "paymentRequired": payload,
            },
        },
    }
    headers = {"Cache-Control": "no-store", **x402_headers}
    return JSONResponse(status_code=402, content=content, headers=headers)


def payment_required(request: Request, body: dict[str, Any]) -> JSONResponse | None:
    """Allow a settled X-Payment-Id through, else return the 402 challenge."""
    payment_id = request.headers.get("x-payment-id", "").strip()
    operation = operation_for_tool(_tool_of(body))
    if payment_id:
        handler = _handler()
        handler.refresh()
        caller_key = _caller_key(request)
        if handler.is_paid(payment_id, caller_key=caller_key, operation=operation):
            from pry.payments.x402.settlement_gate import is_settled

            if is_settled(handler, payment_id):
                request.scope["x402_verified"] = {
                    "payment_id": payment_id,
                    "caller": caller_key,
                    "operation": operation,
                }
                return None
            logger.warning("mcp_x402_payment_not_settled", extra={"payment_id": payment_id})
    return _challenge(request, body)
