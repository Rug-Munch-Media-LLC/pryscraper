# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""The deps-singleton shadow healer must actually heal.

``tests/singleton_shadow.py`` exists because a
``monkeypatch.setattr(<singleton>, "scrape", fake)`` leaves a bound method as an
INSTANCE attribute after undo, which shadows the class for the rest of the
worker's life and breaks every later ``patch("PryScraper.scrape")``. This module
pins the healer's mechanism so it cannot be removed silently.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, patch

if TYPE_CHECKING:
    import pytest


def test_heal_drops_instance_shadow_of_class_attribute() -> None:
    """The exact shape the leak leaves behind: an instance attr named like a
    class method."""
    from pry.core.deps import scraper
    from tests.singleton_shadow import _drop_class_shadows

    cls_attr = type(scraper).__dict__["scrape"]
    scraper.scrape = AsyncMock(return_value={"content": "leaked"})  # the leak
    try:
        assert "scrape" in scraper.__dict__
        _drop_class_shadows(scraper)
        assert "scrape" not in scraper.__dict__
        assert type(scraper).__dict__["scrape"] is cls_attr, "class binding must be untouched"
    finally:
        scraper.__dict__.pop("scrape", None)


def test_heal_leaves_real_instance_state_alone() -> None:
    """A plain instance attribute that does NOT shadow the class is state, not a
    leak — the healer must not delete it."""
    from pry.core.deps import scraper
    from tests.singleton_shadow import _drop_class_shadows

    scraper.__dict__["_test_only_marker"] = 42
    try:
        _drop_class_shadows(scraper)
        assert scraper.__dict__.get("_test_only_marker") == 42
    finally:
        scraper.__dict__.pop("_test_only_marker", None)


def test_heal_never_touches_a_mock_singleton() -> None:
    """``patch.multiple("pry.core.deps", scraper=MagicMock())`` must survive.

    A MagicMock's ``__dict__`` holds ``_mock_return_value`` / ``_mock_side_effect``
    — names that also exist on ``MagicMock``'s class. A naive "drop every key the
    class has" would strip the mock's configured return value mid-test.
    """
    from unittest.mock import MagicMock

    from tests.singleton_shadow import _drop_class_shadows

    mock = MagicMock()
    mock.scrape.return_value = {"content": "kept"}
    _drop_class_shadows(mock)
    assert mock.scrape.return_value == {"content": "kept"}
    assert mock.scrape() == {"content": "kept"}


def test_class_patch_survives_a_previous_instance_patch(monkeypatch: pytest.MonkeyPatch) -> None:
    """Regression: after the leak, a class-level patch must still take effect.

    Pre-fix this returned the leaked value (the class patch was shadowed) —
    which is exactly how the monitor tests read ``assert 'error' in result`` on
    a scrape that never happened.
    """
    from pry.core.deps import scraper
    from tests.singleton_shadow import _drop_class_shadows

    # Reproduce the leak the way monkeypatch leaves it: a bound method on the
    # instance. ``_drop_class_shadows`` is the autouse fixture's work.
    scraper.__dict__["scrape"] = type(scraper).scrape.__get__(scraper)
    _drop_class_shadows(scraper)

    patched = AsyncMock(return_value={"content": "patched"})
    with patch("pry.engine.scraper.PryScraper.scrape", patched):
        assert type(scraper).scrape is patched
        assert "scrape" not in scraper.__dict__
