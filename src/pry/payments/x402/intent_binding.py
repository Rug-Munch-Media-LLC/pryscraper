"""Verify that a claimant is the on-chain payer (F4).

Enforced only after an EIP-7702 receipt would otherwise have been accepted,
so a tx that never matched still surfaces as a 402 rather than a schema 400.
"""

# SPDX-License-Identifier: MIT
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from .intent import payment_intent_digest
from .scheme import normalize_network_id

if TYPE_CHECKING:
    from .intent_proof import IntentProof

__all__ = ["verify_payment_intent"]

log = logging.getLogger(__name__)


def _parties_ok(proof: IntentProof) -> str:
    payer = proof.payer.strip()
    sender = proof.on_chain_from.strip()
    if not payer:
        return "payer is required"
    if not proof.intent_signature.strip():
        return "intent_signature is required"
    if not sender:
        return "on-chain transaction sender unavailable"
    if sender.lower() != payer.lower():
        return f"claimed payer {payer} != on-chain tx from {sender}"
    return ""


def _recover_signer(proof: IntentProof) -> tuple[str, str]:
    try:
        from eth_keys import keys as eth_keys  # type: ignore[import-untyped]
        from eth_keys.exceptions import BadSignature  # type: ignore[import-untyped]
        from eth_utils.exceptions import ValidationError  # type: ignore[import-untyped]
    except ImportError as e:
        log.warning("x402_intent_crypto_unavailable", extra={"error": str(e)})
        return "", "eth-keys is not installed"
    try:
        claim = proof.claim
        digest = payment_intent_digest(
            claim.payment_id,
            claim.tx_hash,
            normalize_network_id(claim.network),
            claim.asset,
            claim.amount_usd,
        )
        raw = bytearray(bytes.fromhex(proof.intent_signature.strip().removeprefix("0x")))
        if len(raw) != 65:
            return "", "intent_signature must be 65 bytes"
        if raw[64] in (27, 28):
            raw[64] -= 27
        elif raw[64] not in (0, 1):
            return "", f"malformed intent_signature v byte: {raw[64]}"
        signer = eth_keys.PublicKey.recover_from_msg_hash(digest, eth_keys.Signature(bytes(raw)))
    except (ValueError, TypeError, BadSignature, ValidationError) as e:
        log.warning("x402_intent_signature_unverifiable", extra={"error": str(e)})
        return "", f"intent_signature is unverifiable: {e}"
    return signer.to_address().lower(), ""


def verify_payment_intent(proof: IntentProof) -> tuple[bool, str]:
    """True when the signed intent and receipt name the same payer."""
    why = _parties_ok(proof)
    if why:
        return False, why
    recovered, why = _recover_signer(proof)
    if why:
        return False, why
    if recovered != proof.payer.strip().lower():
        return False, f"intent signer {recovered} != payer {proof.payer}"
    return True, ""
