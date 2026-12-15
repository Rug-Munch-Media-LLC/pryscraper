"""Pry — Chromium launch channel.

The runtime image ships exactly ONE Chromium build: Playwright's full
``chromium`` (installed with ``playwright install --no-shell``). The separate
``chromium-headless-shell`` binary is not shipped because it duplicates ~260 MB
of the same engine.

Playwright's default ``headless=True`` selects the headless-shell binary, so
every Playwright launch passes ``channel=CHROMIUM_CHANNEL`` instead. That runs
the full build in new-headless mode and keeps headed launches working with the
same single browser, i.e. no capability is traded for the size win.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.

from __future__ import annotations

import glob
import os

CHROMIUM_CHANNEL = "chromium"


def _first_existing(paths: list[str]) -> str | None:
    return next((p for p in paths if p and os.path.isfile(p)), None)


def _executable() -> str | None:
    """Resolve the shipped Chromium binary (full build, not headless-shell)."""
    configured = os.getenv("PRY_CHROMIUM_EXECUTABLE", "").strip()
    found = sorted(glob.glob("/ms-playwright/chromium-*/chrome-linux64/chrome"))
    paths = [
        configured,
        *reversed(found),
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    return _first_existing(paths)


CHROMIUM_EXECUTABLE = _executable()

__all__ = ["CHROMIUM_CHANNEL", "CHROMIUM_EXECUTABLE"]
