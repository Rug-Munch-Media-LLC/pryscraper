# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Heal instance-attribute shadows on the shared ``deps`` singletons.

WHY THIS IS A PLUGIN, NOT A LINE IN CONFTEST. ``conftest.py`` is over its
historical 200-line cap; the mechanism is worth more than its size, so the
isolation lives here and conftest only registers it (same shape as
``tests/tier_health_plugin.py``).

WHAT GOES WRONG WITHOUT IT. ``pry.core.deps`` exposes module-level singletons
(``scraper``, ``automator``, ``parser``, ``extractor``, ``cache`` …). A test
that does

    monkeypatch.setattr(am._scraper, "scrape", fake)

patches a method on the INSTANCE, not the class. ``monkeypatch`` records the
*value it found* — a bound method — as the original, and on undo assigns that
bound method back as an instance attribute. The attribute is now permanent for
the life of the xdist worker and shadows the class.

Every later ``patch("pry.engine.scraper.PryScraper.scrape")`` — which is how
``tests/test_monitor_scheduler.py`` drives the monitor path — then patches a
class the live singleton no longer consults: the real scraper runs, DNS fails
for ``broken.example``, and the monitor test reads

    AssertionError: assert 'error' in {'monitor_id': ..., 'changed': False, ...}

on a scrape that never happened. MEASURED 2026-12-22 on main: `CI / test (push)`
failed 1 of 9724 with exactly that signature, and the leaker was
``tests/test_cov_marketplace.py::test_preset_scrape_paths`` (now fixed to patch
the module attribute). The leak is order- and worker-dependent, which is why it
surfaced only on the 2-worker push run.

The fixture below removes any instance attribute whose name exists on the
singleton's class, restoring the class attribute as the only binding. It is a
cleanup, not a licence: a test that needs to fake a singleton should patch the
module attribute (``monkeypatch.setattr(am, "_scraper", fake)``) or the class.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Generator

#: Singletons from ``pry.core.deps`` that tests fake. Kept explicit so the
#: cleanup never touches an object whose ``__dict__`` is meaningful state.
_SHARED_SINGLETONS = ("scraper", "automator", "parser", "extractor", "cache")


def _drop_class_shadows(obj: Any) -> None:
    """Remove instance attributes that shadow a class attribute of ``obj``."""
    cls = type(obj)
    for name in list(vars(obj)):
        if hasattr(cls, name):
            delattr(obj, name)


def _heal() -> None:
    import pry.core.deps as deps

    for attr in _SHARED_SINGLETONS:
        obj = getattr(deps, attr, None)
        if obj is not None:
            _drop_class_shadows(obj)


@pytest.fixture(autouse=True)
def pry_singleton_shadow_heal() -> Generator[None, None, None]:
    """Forget any instance-attribute shadow left on a shared deps singleton.

    Heals BEFORE the test as well as after: ``monkeypatch`` teardown order is
    not guaranteed relative to this fixture, so a shadow undone late in the
    previous test's teardown is caught here at the next setup.
    """
    _heal()
    yield
    _heal()
