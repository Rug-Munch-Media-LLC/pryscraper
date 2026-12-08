"""Typed claim/proof containers for payment-intent binding (F4).

Data only: one dataclass per file is avoided by keeping two tightly-coupled
records in one module — neither has behaviour, so there is no second
responsibility here.
"""

# SPDX-License-Identifier: MIT
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["IntentProof", "VerifyClaim"]


@dataclass(frozen=True)
class VerifyClaim:
    payment_id: str
    tx_hash: str
    network: str
    asset: str
    amount_usd: float


@dataclass(frozen=True)
class IntentProof:
    claim: VerifyClaim
    payer: str
    intent_signature: str
    on_chain_from: str
