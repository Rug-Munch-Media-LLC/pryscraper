"""Legacy single-asset x402 acceptance-list construction (V1 shape)."""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pry.payments.x402 import X402_DEFAULT_ASSET

from ..enums import X402Network, X402Scheme
from ..networks import (
    _asset_on_network,
    _default_networks_for_asset,
    resolve_pay_to,
)
from ..verification import has_verification_path
from .catalog import _to_atomic

if TYPE_CHECKING:
    from .context import AcceptRequest


def _legacy_option(req: AcceptRequest, network: str, asset: str, amount: int) -> dict[str, Any]:
    """One V1 accept entry for a verifiable (network, asset) pair."""
    return {
        "scheme": X402Scheme.EXACT.value,
        "network": network,
        "maxAmountRequired": str(amount),
        "resource": req.resource_url,
        "description": req.description or req.price_info.get("description", req.operation),
        "mimeType": req.mime_type,
        "payToAddress": resolve_pay_to(network),
        "asset": asset,
        "extra": {"name": asset, "version": "2", "operation": req.operation},
    }


def build_legacy_accepts(req: AcceptRequest) -> list[dict[str, Any]]:
    """Build the V1 single-asset accepts list.

    Only networks with a reachable verifier are advertised (F5). The BASE
    fallback is emitted only when BASE itself is verifiable — an unverifiable
    fallback is a payment option the server can never honour.
    """
    operation = req.operation
    price_info = req.price_info
    resource_url = req.resource_url
    description = req.description
    mime_type = req.mime_type
    networks = req.preferred_networks or _default_networks_for_asset(X402_DEFAULT_ASSET)
    assets = req.preferred_assets or [X402_DEFAULT_ASSET]
    accepts: list[dict[str, Any]] = []
    for network in networks:
        if not has_verification_path(network):
            continue
        for asset in assets:
            if not _asset_on_network(asset, network):
                continue
            amount = _to_atomic(price_info["price_usd"], asset)
            accepts.append(_legacy_option(req, network, asset, amount))
    if accepts:
        return accepts
    # Final fallback, only when BASE can actually be verified (F5).
    if not has_verification_path(X402Network.BASE.value):
        return []
    fallback_pay_to = resolve_pay_to(X402Network.BASE.value)
    return [
        {
            "scheme": X402Scheme.EXACT.value,
            "network": X402Network.BASE.value,
            "maxAmountRequired": str(req.amount_atomic),
            "resource": resource_url,
            "description": description or price_info.get("description", operation),
            "mimeType": mime_type,
            "payToAddress": fallback_pay_to,
            "asset": X402_DEFAULT_ASSET,
            "extra": {"name": X402_DEFAULT_ASSET, "version": "2", "operation": operation},
        }
    ]
