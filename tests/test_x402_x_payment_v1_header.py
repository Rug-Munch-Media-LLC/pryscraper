# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""x402 v1 X-PAYMENT header is accepted alongside the v2 PAYMENT-SIGNATURE.

A v1 x402 client sends the payment payload in ``X-PAYMENT``; the v2 spec
renamed the header to ``PAYMENT-SIGNATURE``. The gate must serve a paid call
from either header and must still answer a fresh 402 challenge when no payment
is presented at all.
"""

from __future__ import annotations

import base64
import json
from typing import TYPE_CHECKING, Any

from tests._x402_stage_fakes import (
    _fake_middleware,
    _FakeApp,
    _FakeHandler,
    _Recorder,
)

if TYPE_CHECKING:
    import pytest

PAID_PATH = "/v1/scrape"


def _sig(payload: dict[str, Any]) -> str:
    return base64.b64encode(json.dumps(payload).encode()).decode()


def _payload() -> dict[str, Any]:
    return {
        "payment_id": "p1",
        "tx_hash": "0xabc",
        "network": "base",
        "asset": "USDC",
        "amount_usd": 0.001,
    }


def _scope(header: tuple[bytes, bytes] | None) -> dict[str, Any]:
    headers = [header] if header is not None else []
    return {
        "type": "http",
        "method": "POST",
        "path": PAID_PATH,
        "headers": headers,
        "client": ("10.0.0.9", 1234),
    }


def _response_status(recorder: _Recorder) -> int | None:
    start = next((f for f in recorder.frames if f["type"] == "http.response.start"), None)
    return (start or {}).get("status")


def _patch_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    from pry.payments.x402_middleware import enforcement_payment as payment

    monkeypatch.setattr(payment, "_attestation_rejected", lambda *a, **k: (True, {}))
    monkeypatch.setattr(payment, "_attested_atomic_for", lambda *a, **k: None)
    monkeypatch.setattr(payment, "_price_bound", lambda *a, **k: True)


async def _drive(
    monkeypatch: pytest.MonkeyPatch, header: tuple[bytes, bytes] | None
) -> tuple[Any, int | None]:
    mw = _fake_middleware(monkeypatch, app=_FakeApp(), handler=_FakeHandler(), network="base")
    rec = _Recorder()
    await mw(_scope(header), None, rec)
    return mw, _response_status(rec)


async def _assert_header_pays(monkeypatch: pytest.MonkeyPatch, name: bytes) -> int | None:
    sig = _sig(_payload())
    mw, status = await _drive(monkeypatch, (name, sig.encode()))
    assert status == 200
    assert mw.app.calls
    assert "verify" in mw.handler.calls
    assert "settle" in mw.handler.calls
    return status


async def _assert_no_payment_challenges(monkeypatch: pytest.MonkeyPatch) -> int | None:
    mw, status = await _drive(monkeypatch, None)
    assert status == 402
    assert not mw.app.calls
    return status


async def test_x402_accepts_v1_x_payment_header(monkeypatch: pytest.MonkeyPatch) -> None:
    """PAYMENT-SIGNATURE (v2) and X-PAYMENT (v1) both pay; no header gets 402."""
    _patch_checks(monkeypatch)
    assert await _assert_header_pays(monkeypatch, b"payment-signature") == 200
    assert await _assert_header_pays(monkeypatch, b"x-payment") == 200
    assert await _assert_no_payment_challenges(monkeypatch) == 402
