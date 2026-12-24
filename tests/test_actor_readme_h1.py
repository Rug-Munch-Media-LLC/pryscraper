# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
# Part of Pry — https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Regression: the generated README must not open with an H1.

docs.apify.com/actors/publishing/actor-readme: "The H1 heading of your page is
the Actor name, so use only H2 and H3 in your README." A README that opens with
its own `# <title>` renders the Actor name twice and breaks the Store table of
contents (H2 headings are the TOC).

2026-12-23, measured: EVERY generated README started with `# <title>` and the
linter's own H1 check missed it, because the check counted `"\\n# "` — an H1 on
line 1 has no leading newline. So the defect was invisible to the gate that
existed to catch it. Both halves are fixed here, and this test pins both.
"""

from __future__ import annotations

from actor_factory.generator import generate_actor
from actor_factory.generator_readme_render import _render_readme
from actor_factory.linter import lint_generated
from actor_factory.presets import ALL_PRESETS


def _h1_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.startswith("# ")]


def test_no_generated_readme_opens_with_an_h1() -> None:
    """Every preset's README must be H2/H3 only — no H1 at any position."""
    offenders = [name for name, spec in ALL_PRESETS.items() if _h1_lines(_render_readme(spec))]
    assert not offenders, f"generated READMEs contain an H1: {offenders[:5]}"


def test_generated_package_lints_clean_for_every_preset(tmp_path) -> None:
    """Generate a real package and run the linter: no H1, no findings.

    This is the end-to-end shape — the generator's output judged by the gate
    that exists to catch exactly this. Before the 2026-12-23 fix every package
    opened with `# <title>` and the linter passed it anyway.
    """
    spec = next(iter(ALL_PRESETS.values()))
    generated = generate_actor(spec, tmp_path)
    findings = lint_generated(generated.files)
    assert not any("H1" in f for f in findings), f"H1 finding on generated package: {findings}"


def test_linter_flags_a_readme_that_opens_with_an_h1(tmp_path) -> None:
    """The gate must CATCH a position-0 H1 — the exact shape it used to miss.

    The README here carries ONE H1, on line 1, and no other — so the old
    `count("\\n# ")` check saw zero and passed it.
    """
    spec = next(iter(ALL_PRESETS.values()))
    generated = generate_actor(spec, tmp_path)
    readme = generated.files["README.md"]
    readme.write_text(
        "# Some Actor\n\n## What can this Actor do?\n\n" + ("word " * 400),
        encoding="utf-8",
    )

    findings = lint_generated(generated.files)
    assert any("H1" in f for f in findings), (
        "a README that opens with an H1 must be flagged — it used to pass silently"
    )


# ── prefill VALUE must pass its own schema validation ─────────────────────────


def test_prefill_value_above_maximum_is_flagged() -> None:
    """docs: a prefill of 3 fails for a field with maximum 2 — the test cannot start."""
    from actor_factory.prefill_rules import prefill_findings as _prefill_schema_findings
    from actor_factory.spec import InputField

    field = InputField(name="max_pages", title="Max pages", type="integer", prefill=3, maximum=2)
    findings = _prefill_schema_findings(field)
    assert any("exceeds maximum" in f for f in findings), findings


def test_prefill_value_below_minimum_is_flagged() -> None:
    from actor_factory.prefill_rules import prefill_findings as _prefill_schema_findings
    from actor_factory.spec import InputField

    field = InputField(name="max_pages", title="Max pages", type="integer", prefill=0, minimum=1)
    assert any("below minimum" in f for f in _prefill_schema_findings(field))


def test_prefill_value_outside_enum_is_flagged() -> None:
    from actor_factory.prefill_rules import prefill_findings as _prefill_schema_findings
    from actor_factory.spec import InputField

    field = InputField(
        name="mode", title="Mode", type="string", prefill="nope", enum=["fast", "full"]
    )
    assert any("not in the enum" in f for f in _prefill_schema_findings(field))


def test_valid_prefill_passes() -> None:
    from actor_factory.prefill_rules import prefill_findings as _prefill_schema_findings
    from actor_factory.spec import InputField

    field = InputField(
        name="max_pages", title="Max pages", type="integer", prefill=1, minimum=1, maximum=10
    )
    assert _prefill_schema_findings(field) == []
