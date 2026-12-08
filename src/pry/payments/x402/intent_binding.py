"""Pry — verify that a claimant is the on-chain payer (F4).

Enforced only after an EIP-7702 receipt would otherwise have been accepted,
so a tx that never matched still surfaces as a 402 rather than a schema 400.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
from __future__ import annotations

from .intent import payment_intent_digest
from .scheme import normalize_network_id

__all__ = ["verify_payment_intent"]


def verify_payment_intent(
    *,
    payment_id: str,
    tx_hash: str,
    network: str,
    asset: str,
    amount_usd: float,
    payer: str,
    intent_signature: str,
    on_chain_from: str,
) -> tuple[bool, str]:
    """True when the signed intent and the receipt name the same payer."""
    payer = (payer or "").strip()
    on_chain_from = (on_chain_from or "").strip()
    if not payer:
        return False, "payer is required"
    if not intent_signature:
        return False, "intent_signature is required"
    if not on_chain_from:
        return False, "on-chain transaction sender unavailable"
    if on_chain_from.lower() != payer.lower():
        return False, f"claimed payer {payer} != on-chain tx from {on_chain_from}"
    try:
        from eth_keys import keys as eth_keys  # type: ignore[import-untyped]
        from eth_keys.exceptions import BadSignature  # type: ignore[import-untyped]
        from eth_utils.exceptions import ValidationError  # type: ignore[import-untyped]
    except ImportError:
        return False, "eth-keys is not installed"
    try:
        digest = payment_intent_digest(
            payment_id, tx_hash, normalize_network_id(network), asset, amount_usd
        )
        raw = bytearray(bytes.fromhex(intent_signature.strip().removeprefix("0x")))
        if len(raw) != 65:
            return False, "intent_signature must be 65 bytes"
        if raw[64] in (27, 28):
            raw[64] -= 27  # eth_keys wants the recovery id {0,1}
        elif raw[64] not in (0, 1):
            return False, f"malformed intent_signature v byte: {raw[64]}"
        signer = eth_keys.PublicKey.recover_from_msg_hash(digest, eth_keys.Signature(bytes(raw)))
    except (ValueError, TypeError, BadSignature, ValidationError) as e:
        return False, f"intent_signature is unverifiable: {e}"
    recovered: str = signer.to_address().lower()
    if recovered != payer.lower():
        return False, f"intent signer {recovered} != payer {payer}"
    return True, ""
