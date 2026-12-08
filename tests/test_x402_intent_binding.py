"""F4: a copied tx hash is not a bearer voucher — the claimant must be the payer."""

# SPDX-License-Identifier: MIT
from __future__ import annotations

import pytest
from eth_keys import keys as eth_keys

from pry.payments.x402.handler import X402Handler
from pry.payments.x402.intent import payment_intent_digest

PAYER_KEY = "0x" + "22" * 32
NETWORK = "eip155:8453"
ASSET = "USDC"
AMOUNT = 0.01


class _FakeRouter:
    """An otherwise-accepted EIP-7702 receipt naming a specific sender."""

    def __init__(self, sender: str) -> None:
        self.sender = sender

    async def verify(self, **kwargs: object) -> dict[str, object]:
        return {
            "verified": True,
            "reason": "",
            "settlement": {"status": "0x1"},
            "facilitator": "eip-7702",
            "payer": self.sender,
        }


def _handler(tmp_path: object, sender: str) -> X402Handler:
    return X402Handler(
        router=_FakeRouter(sender),  # type: ignore[arg-type]
        payments_file=tmp_path / "payments.jsonl",  # type: ignore[operator]
        settlements_file=tmp_path / "settlements.jsonl",  # type: ignore[operator]
    )


def _sign(payment_id: str, tx_hash: str, key_hex: str) -> str:
    private = eth_keys.PrivateKey(bytes.fromhex(key_hex.removeprefix("0x")))
    sig = private.sign_msg_hash(payment_intent_digest(payment_id, tx_hash, NETWORK, ASSET, AMOUNT))
    return (
        "0x"
        + sig.r.to_bytes(32, "big").hex()
        + sig.s.to_bytes(32, "big").hex()
        + (sig.v + 27).to_bytes(1, "big").hex()
    )


def _signed_intent(payment_id: str, tx_hash: str) -> tuple[str, str]:
    private = eth_keys.PrivateKey(bytes.fromhex(PAYER_KEY.removeprefix("0x")))
    return private.public_key.to_checksum_address(), _sign(payment_id, tx_hash, PAYER_KEY)


@pytest.mark.asyncio
async def test_watcher_cannot_claim_another_payers_tx(tmp_path: object) -> None:
    payment_id, tx_hash = "watchpid", "0x" + "aa" * 32
    payer, _ = _signed_intent(payment_id, tx_hash)
    result = await _handler(tmp_path, payer).verify_payment(
        payment_id,
        tx_hash,
        network=NETWORK,
        asset=ASSET,
        amount_usd=AMOUNT,
    )
    assert result["verified"] is False
    assert "intent" in result["reason"]
    assert result["http_status"] == 400


@pytest.mark.asyncio
async def test_wrong_key_cannot_claim_the_tx(tmp_path: object) -> None:
    payment_id, tx_hash = "wrongkeypid", "0x" + "bb" * 32
    payer, _ = _signed_intent(payment_id, tx_hash)
    signature = _sign(payment_id, tx_hash, "0x" + "33" * 32)  # attacker's key
    result = await _handler(tmp_path, payer).verify_payment(
        payment_id,
        tx_hash,
        network=NETWORK,
        asset=ASSET,
        amount_usd=AMOUNT,
        payer=payer,
        intent_signature=signature,
    )
    assert result["verified"] is False
    assert "intent signer" in result["reason"]


@pytest.mark.asyncio
async def test_payer_with_valid_signed_intent_is_verified(tmp_path: object) -> None:
    payment_id, tx_hash = "honestpid", "0x" + "cc" * 32
    payer, signature = _signed_intent(payment_id, tx_hash)
    result = await _handler(tmp_path, payer).verify_payment(
        payment_id,
        tx_hash,
        network=NETWORK,
        asset=ASSET,
        amount_usd=AMOUNT,
        payer=payer,
        intent_signature=signature,
    )
    assert result["verified"] is True, result
