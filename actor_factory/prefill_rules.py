# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Prefill-validation rules for the Apify Actor Factory.

docs.apify.com/actors/publishing/test: "The test builds its input from the
schema's `prefill` values. Every required field needs a `prefill` value, and
every value must pass the schema's validation. For example, a `prefill` of `3`
fails for a field with `"maximum": 2`."

That is the documented cause of "the test couldn't start the Actor" — and it
was silent: the store-readiness linter checked that a prefill EXISTS, never
that its value is VALID (measured 2026-12-23, 0 violations across 113 actors,
so this is a guard rather than a fix).

Kept in its own module (R0): `linter.py` already carries a 96-line host table
and the quality gate refuses growth in a mixed data+logic module.

Public surface: ``prefill_findings(field)``.
"""

from __future__ import annotations

from typing import Any


def _scalar(value: Any) -> Any:
    """The comparable value of one prefill entry (url entries carry a dict)."""
    if isinstance(value, dict):
        return value.get("url") or value.get("value")
    return value


def _over_maximum(field: Any, value: Any) -> list[str]:
    """The numeric prefill must not exceed the field's declared maximum."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return []
    if field.maximum is None or value <= field.maximum:
        return []
    return [
        f"prefill {value!r} for '{field.name}' exceeds maximum {field.maximum} "
        "- the daily test cannot start the Actor"
    ]


def _below_minimum(field: Any, value: Any) -> list[str]:
    """The numeric prefill must not sit below the field's declared minimum."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return []
    if field.minimum is None or value >= field.minimum:
        return []
    return [
        f"prefill {value!r} for '{field.name}' is below minimum {field.minimum} "
        "- the daily test cannot start the Actor"
    ]


def _enum(field: Any, value: Any) -> list[str]:
    """An enum prefill must be one of the field's declared options."""
    if not field.enum or value is None:
        return []
    if str(value) in [str(e) for e in field.enum]:
        return []
    return [
        f"prefill {value!r} for '{field.name}' is not in the enum "
        f"{field.enum} - the daily test cannot start the Actor"
    ]


def prefill_findings(field: Any) -> list[str]:
    """Findings for one input field whose prefill would fail validation."""
    if field.prefill is None:
        return []
    values = field.prefill if isinstance(field.prefill, list) else [field.prefill]
    out: list[str] = []
    for entry in values:
        value = _scalar(entry)
        out.extend(_over_maximum(field, value))
        out.extend(_below_minimum(field, value))
        out.extend(_enum(field, value))
    return out
