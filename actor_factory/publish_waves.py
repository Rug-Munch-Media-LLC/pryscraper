# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC

"""Publish waves — the launch order over the actor catalog.

``flagships`` are the hand-written Store-copy actors (the keys of
``store_listing._OVERRIDES``); ``rest`` is the remainder of the catalog.
"""

from __future__ import annotations

from actor_factory.store_listing import _OVERRIDES

_FLAGSHIP_NAMES: tuple[str, ...] = tuple(sorted(_OVERRIDES))


def wave_names(wave: str, *, all_names: list[str] | tuple[str, ...]) -> tuple[str, ...]:
    """Preset names in a publish wave; an unknown wave raises ``ValueError``."""
    if wave == "flagships":
        wanted = set(_FLAGSHIP_NAMES)
        return tuple(n for n in all_names if n in wanted)
    if wave == "rest":
        wanted = set(_FLAGSHIP_NAMES)
        return tuple(n for n in all_names if n not in wanted)
    raise ValueError(f"unknown publish wave '{wave}' (expected flagships|rest)")
