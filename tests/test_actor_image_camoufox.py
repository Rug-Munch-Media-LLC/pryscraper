"""The actor image must ship the Camoufox + curl_cffi rungs.

25 of 94 platform runs wrote 0 dataset items with `camoufox_not_available`
(2026-12-19 audit): the curated actor lock in ``actor_factory.publish`` did
not carry camoufox/curl_cffi, so ``_tier_camoufox`` and
``_tier_tls_fingerprint`` were dead in the deployed image. Both are CORE
dependencies in pyproject; this test pins them into the actor image closure.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
from __future__ import annotations

from pathlib import Path

from actor_factory import publish
from actor_factory.generator_templates import DOCKERFILE_TEMPLATE

REPO = Path(__file__).resolve().parents[1]

#: The two rungs the image must back (see pry.engine.tiers_browser).
REQUIRED = ("camoufox", "curl_cffi")


def _locked_names(lock: str) -> set[str]:
    names: set[str] = set()
    for line in lock.splitlines():
        if "==" not in line or line.startswith("#"):
            continue
        raw = line.split("==")[0].split("[")[0]
        names.add(publish._lock_name(raw))
    return names


def test_actor_image_ships_camoufox_and_curl_cffi() -> None:
    """The curated actor lock and the generated Dockerfile carry both rungs."""
    lock = publish._actor_lock_contents(REPO / "requirements.lock")
    pinned = _locked_names(lock)
    missing = [p for p in REQUIRED if publish._lock_name(p) not in pinned]
    assert not missing, f"actor runtime lock lacks {missing}"
    assert "python -m camoufox fetch" in DOCKERFILE_TEMPLATE
