"""Reachability of a real verifier for an x402 network (F5).

Split out of ``networks.py`` (a catalogue, not a policy module): one public
function, one reason to change.
"""

# SPDX-License-Identifier: MIT
from __future__ import annotations

import pry.payments.x402._config as _cfg

from .networks import (
    CAIP2_NETWORK_IDS,
    VERIFICATION_STATUS,
    network_family,
    normalize_network_id,
)

__all__ = ["has_verification_path"]


def _evm_rpc_configured(network: str) -> bool:
    network_id = normalize_network_id(network)
    short = next((k for k, v in CAIP2_NETWORK_IDS.items() if v == network_id), "")
    return any(key and bool(_cfg.EIP7702_RPC.get(key)) for key in (network, network_id, short))


def has_verification_path(network: str) -> bool:
    """True only when a REAL verifier exists for this network."""
    family = network_family(network)
    if not VERIFICATION_STATUS.get(family, {}).get("real", False):
        return False
    return _evm_rpc_configured(network) if family == "evm" else True
