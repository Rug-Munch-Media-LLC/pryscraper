"""Pry - solve Mojeek's Altcha proof-of-work widget.

The widget ignores synthetic clicks: it only starts on a *trusted* pointer
event. A real ``page.mouse.down/up`` on the checkbox lets it solve its own PoW.
Its verification navigates, destroying the JS execution context, so the
resulting Playwright error is the success signal rather than a failure.
Measured 2026-12-20: the widget HAS ``.altcha`` with ``data-state="unverified"``
before the click, and the evaluate right after throws after navigation.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

_CHECKBOX = ".altcha-checkbox-wrap"
_PROBE = (
    "()=>({s:document.querySelector('.altcha')?.getAttribute('data-state') ?? null, "
    "ob:document.querySelectorAll('a.ob, h2 a[href^=\"http\"]').length})"
)


async def _click_widget(page: Any, box: Any) -> bool:
    bounds = await box.bounding_box()
    if not bounds:
        return False
    await page.mouse.move(bounds["x"] + bounds["width"] / 2, bounds["y"] + bounds["height"] / 2)
    await page.mouse.down()
    await page.wait_for_timeout(150)
    await page.mouse.up()
    return True


def _verified(info: Any) -> bool:
    return info.get("s") == "verified" or int(info.get("ob") or 0) > 0


async def _read_info(page: Any) -> Any | None:
    from playwright.async_api import Error as PlaywrightError

    try:
        return await page.evaluate(_PROBE)
    except PlaywrightError:
        logger.debug("altcha_probe_failed")
        return None


async def _poll_verified(page: Any, attempts: int) -> bool:
    for _ in range(attempts):
        await page.wait_for_timeout(1500)
        info = await _read_info(page)
        if info is None:
            logger.debug("altcha_verified_by_navigation")
            return True
        if _verified(info):
            return True
    return False


async def solve_altcha(page: Any, attempts: int = 10) -> bool:
    """Click the widget and wait for verification. Never raises.

    Returns True when the widget verified, results appeared, or the page
    navigated away (navigation only happens after a successful post).
    """
    await page.wait_for_timeout(1000)
    box = await page.query_selector(_CHECKBOX)
    if not box:
        return False
    if not await _click_widget(page, box):
        return False
    return await _poll_verified(page, attempts)


__all__ = ["solve_altcha"]
