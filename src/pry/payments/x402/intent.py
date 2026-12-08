"""Pry — signed payment-intent digest shared with x402-coffer (F4).

A bare tx hash is a bearer voucher: anyone watching the merchant's incoming
transfers can POST someone else's hash and be served. The intent binds the
claim to ``(payment_id, tx_hash, network, asset, amount_usd)`` with a signature
recoverable to the payer. Wire format is IDENTICAL to x402-coffer's digest so
one client implementation can pay either service.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
from __future__ import annotations

from decimal import Decimal, InvalidOperation

from eth_utils.crypto import keccak  # type: ignore[import-untyped]

# The type hash is COMPUTED from the type string, never written down as bytes.
INTENT_TYPE_STRING = (
    "PaymentIntent(string paymentId,string txHash,string network,string asset,string amountUsd)"
)
INTENT_TYPE_HASH: bytes = keccak(text=INTENT_TYPE_STRING)
INTENT_DOMAIN_TAG: bytes = b"x402-coffer.payment-intent.v1"

__all__ = ["payment_intent_digest"]


def _canonical_amount_usd(amount_usd: float) -> str:
    try:
        value = Decimal(str(amount_usd))
    except (InvalidOperation, ValueError) as e:
        raise ValueError(f"amount_usd is not a decimal number: {amount_usd!r}") from e
    if not value.is_finite() or value <= 0:
        raise ValueError(f"amount_usd must be a positive finite number: {amount_usd!r}")
    text = format(value.normalize(), "f")
    return "0" if text in ("-0", "") else text


def _struct_hash(
    payment_id: str, tx_hash: str, network: str, asset: str, amount_usd: float
) -> bytes:
    return keccak(
        INTENT_TYPE_HASH
        + keccak(text=str(payment_id))
        + keccak(text=str(tx_hash))
        + keccak(text=str(network).strip().lower())
        + keccak(text=str(asset).strip().upper())
        + keccak(text=_canonical_amount_usd(amount_usd))
    )


def payment_intent_digest(
    payment_id: str, tx_hash: str, network: str, asset: str, amount_usd: float
) -> bytes:
    """Digest the payer signs to bind themself to this exact claim."""
    return keccak(INTENT_DOMAIN_TAG + _struct_hash(payment_id, tx_hash, network, asset, amount_usd))
