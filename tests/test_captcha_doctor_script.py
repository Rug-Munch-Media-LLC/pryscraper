"""Regression: the captcha doctor script must run against the current diagnostics.

`captcha_doctor.py` read `report["token_providers_unavailable"]`, a key the
diagnostics dropped when the paid providers were retired (af739dc7), so
`make captcha-doctor` died with KeyError and no test noticed.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_captcha_doctor_reports_without_crashing() -> None:
    """Exit 0 and print the ladder JSON; a KeyError is a regression."""
    proc = subprocess.run(  # noqa: S603 - fixed argv, sys.executable + repo script
        [sys.executable, str(REPO / "scripts" / "captcha_doctor.py")],
        capture_output=True,
        text=True,
        timeout=180,
        cwd=REPO,
    )
    assert proc.returncode == 0, proc.stderr[-800:]
    assert '"order"' in proc.stdout
    assert "Traceback" not in proc.stderr


def test_captcha_doctor_keys_only() -> None:
    """`--keys-only` prints just the provisioning block and exits 0."""
    proc = subprocess.run(  # noqa: S603 - fixed argv, sys.executable + repo script
        [sys.executable, str(REPO / "scripts" / "captcha_doctor.py"), "--keys-only"],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=REPO,
    )
    assert proc.returncode == 0, proc.stderr[-400:]
    assert "PRY_CAPTCHA_ENV_FILE" in proc.stdout
