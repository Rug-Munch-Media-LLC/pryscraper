"""Regression: EIP-3009 settle calldata must encode v as 27/28.

Circle's FiatTokenV2 passes ``v`` straight to ``ecrecover``; the local
eth_keys VERIFY path wants {0,1}. The two contexts differ on purpose.
"""

# SPDX-License-Identifier: MIT
from __future__ import annotations

import pytest

from pry.payments.x402.self_facilitator import SelfFacilitator

# selector (4) + from, to, value, validAfter, validBefore, nonce (6 x 32)
_V_WORD = 4 + 6 * 32
_PAY_TO = "0x" + "22" * 20


def _auth(v: int) -> dict[str, object]:
    return {
        "from": "0x" + "11" * 20,
        "to": _PAY_TO,
        "value": "10000",
        "validAfter": 0,
        "validBefore": 2**32,
        "nonce": "0x" + "33" * 32,
        "v": v,
        "r": "0x" + "44" * 32,
        "s": "0x" + "55" * 32,
    }


def _facilitator(tmp_path: object) -> SelfFacilitator:
    return SelfFacilitator(
        pay_to=_PAY_TO,
        nonce_path=tmp_path / "nonces.json",  # type: ignore[operator]
    )


@pytest.mark.parametrize(("input_v", "expected"), [(0, 27), (1, 28), (27, 27), (28, 28)])
def test_settle_calldata_v_word_is_ecrecover_compatible(
    tmp_path: object, input_v: int, expected: int
) -> None:
    calldata = _facilitator(tmp_path)._build_transfer_with_auth_calldata(_auth(input_v))
    raw = bytes.fromhex(calldata.removeprefix("0x"))
    word = int.from_bytes(raw[_V_WORD : _V_WORD + 32], "big")
    assert word == expected, f"v={input_v} encoded as {word}, ecrecover needs {expected}"
