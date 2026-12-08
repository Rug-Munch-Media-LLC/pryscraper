"""F5: never advertise a network whose verification path does not exist."""

# SPDX-License-Identifier: MIT
from __future__ import annotations

from pry.payments.x402 import _config
from pry.payments.x402.scheme import build_multi_asset_accepts, build_payment_required


def test_unroutable_evm_network_is_not_advertised(monkeypatch: object) -> None:
    monkeypatch.setitem(_config.EIP7702_RPC, "base", "")  # type: ignore[attr-defined]
    accepts = build_multi_asset_accepts("scrape")
    assert not any(a["network"] == "eip155:8453" for a in accepts), accepts
    # Solana has its own verifier and stays advertisable.
    assert any(a["network"] == "solana:mainnet" for a in accepts)


def test_legacy_fallback_never_advertises_unverifiable_base(monkeypatch: object) -> None:
    monkeypatch.setitem(_config.EIP7702_RPC, "base", "")  # type: ignore[attr-defined]
    body = build_payment_required("scrape", preferred_networks=["eip155:8453"])
    assert body["accepts"] == [], body


def test_challenge_surface_tables_exclude_unverifiable_networks(monkeypatch: object) -> None:
    monkeypatch.setitem(_config.EIP7702_RPC, "base", "")  # type: ignore[attr-defined]
    body = build_payment_required("scrape", multi_asset=True)
    assert all(n["network"] != "eip155:8453" for n in body["networks"])
    assert all(a["network"] != "eip155:8453" for a in body["supported_assets"])


def test_verifier_gate_reads_config_at_call_time(monkeypatch: object) -> None:
    """A swapped config object must change the advertised surface (F5).

    Pins the xdist-order bug: caching the RPC dict at import time let an older
    dict keep Base advertised after another test replaced the module attribute.
    """
    from pry.payments.x402.scheme import build_multi_asset_accepts

    monkeypatch.setattr(
        _config, "EIP7702_RPC", {k: v for k, v in _config.EIP7702_RPC.items() if k != "base"}
    )
    accepts = build_multi_asset_accepts("scrape")
    assert not any(a["network"] == "eip155:8453" for a in accepts), accepts
