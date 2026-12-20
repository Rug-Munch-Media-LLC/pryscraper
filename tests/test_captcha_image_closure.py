"""The deployed image ships the free CAPTCHA lanes (docs/CAPTCHA-POLICY.md).

The ladder is ON by default, and three of its rungs (T3 ONNX OCR, T2 audio
ASR, T4 vision) only run when their engine is installed. They live in the
``captcha`` extra, so the image lock must carry that extra — otherwise the
deployed image boots with T0/T1/T5 only and T2/T3/T4 are dead lanes.

This module pins the lock, not the network: no build, no docker.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

#: Distribution names the T2/T3/T4 rungs import (see
#: pry/engine/captcha/{audio_asr,image_ocr,vision}.py).
CAPTCHA_ENGINES = ("ddddocr", "onnxruntime", "faster-whisper", "opencv-python-headless")


def _pinned_names(lock_text: str) -> set[str]:
    names: set[str] = set()
    for line in lock_text.splitlines():
        match = re.match(r"^([A-Za-z0-9_.-]+)==", line.strip())
        if match:
            names.add(match.group(1).lower().replace("_", "-"))
    return names


def test_image_lock_carries_the_captcha_engines() -> None:
    """The Docker image lock must pin every CAPTCHA engine the ladder imports."""
    pinned = _pinned_names((REPO / "requirements.docker.lock").read_text())
    missing = [engine for engine in CAPTCHA_ENGINES if engine not in pinned]
    assert not missing, (
        f"requirements.docker.lock lacks CAPTCHA engines {missing} — "
        "T2/T3/T4 lanes would be dead in the deployed image; "
        "run scripts/gen-docker-lock.py (the captcha extra is in IMAGE_EXTRAS)"
    )


def test_gen_docker_lock_includes_the_captcha_extra() -> None:
    """The lock generator must keep the captcha extra in its export argv."""
    source = (REPO / "scripts" / "gen-docker-lock.py").read_text()
    assert re.search(r'^IMAGE_EXTRAS[^=]*=\s*\([^)]*"captcha"', source, re.M), (
        "gen-docker-lock.py lost the captcha extra from IMAGE_EXTRAS; "
        "regenerating the lock would silently drop the CAPTCHA engines again"
    )
