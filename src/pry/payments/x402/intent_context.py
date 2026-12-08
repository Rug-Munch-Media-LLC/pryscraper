"""Per-request binding of the claimant's intent to a handler (F4).

Callers bind BEFORE verify; the handler consumes the binding during the
EIP-7702 gate and does not expose it as another public verify parameter.
"""

# SPDX-License-Identifier: MIT
from __future__ import annotations

from dataclasses import dataclass

from .intent_proof import IntentProof

__all__ = ["bind_intent"]


@dataclass(frozen=True)
class _Bound:
    payer: str
    signature: str


def bind_intent(handler: object, payer: str, signature: str) -> None:
    """Attach this request's payer + signature to the handler instance."""
    handler._bound_intent = _Bound(payer, signature)


def _bound_proof(handler: object, claim: object, sender: str) -> IntentProof:
    """Private bridge for the verify mixin (not part of the public surface)."""
    bound = getattr(handler, "_bound_intent", None)
    return IntentProof(
        claim=claim,  # type: ignore[arg-type]
        payer=getattr(bound, "payer", ""),
        intent_signature=getattr(bound, "signature", ""),
        on_chain_from=sender,
    )
