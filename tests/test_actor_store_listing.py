# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.
"""Store listing copy + README linter checks.

Covers the three fixes:
- the 10 flagship ``_OVERRIDES`` in ``store_listing.py`` honour the documented
  title/seoTitle (40-50) and seoDescription (140-156) lengths, and the linter
  flags any override outside them;
- the README linter enforces H2/H3 only (no H4+) plus a >=300-word body;
- the README "How to use this Actor" curl example uses the real actor id and
  the ``/runs`` endpoint, and the actor-family link uses the org handle.
"""

from __future__ import annotations

from actor_factory.generator import generate_actor
from actor_factory.generator_readme import _render_readme
from actor_factory.linter import lint_actor
from actor_factory.presets import ALL_PRESETS
from actor_factory.store_listing import _OVERRIDES, build_listing

# ── item 43: flagship override lengths ───────────────────────────────────────

_TITLE_RANGE = (40, 50)
_SEO_DESC_RANGE = (140, 156)


class TestFlagshipListingOverrides:
    def test_overrides_are_the_ten_flagships(self) -> None:
        assert len(_OVERRIDES) == 10

    def test_title_and_seo_title_within_range(self) -> None:
        for name in _OVERRIDES:
            listing = build_listing(ALL_PRESETS[name])
            for key in ("title", "seoTitle"):
                length = len(listing[key])
                assert _TITLE_RANGE[0] <= length <= _TITLE_RANGE[1], (
                    f"{name}.{key} length {length}: {listing[key]!r}"
                )

    def test_seo_description_within_range(self) -> None:
        for name in _OVERRIDES:
            desc = build_listing(ALL_PRESETS[name])["seoDescription"]
            assert _SEO_DESC_RANGE[0] <= len(desc) <= _SEO_DESC_RANGE[1], (
                f"{name}.seoDescription length {len(desc)}: {desc!r}"
            )

    def test_linter_flags_override_out_of_range(self, monkeypatch) -> None:
        """An out-of-range override must surface as a lint finding."""
        from actor_factory import store_listing

        patched = dict(_OVERRIDES)
        patched["pry-universal-scraper"] = {
            **patched["pry-universal-scraper"],
            "title": "Too short",
        }
        monkeypatch.setattr(store_listing, "_OVERRIDES", patched)
        findings = lint_actor(ALL_PRESETS["pry-universal-scraper"])
        assert any("listing title length" in f for f in findings)


# ── item 47: README H2/H3 + word count ───────────────────────────────────────


class TestReadmeHeadingLinter:
    def _generate(self, name: str):
        import tempfile
        from pathlib import Path

        return generate_actor(ALL_PRESETS[name], Path(tempfile.mkdtemp()))

    def test_generated_readme_is_lint_clean(self) -> None:
        from actor_factory.linter import lint_generated

        g = self._generate("pry-universal-scraper")
        assert lint_generated(g.files) == []

    def test_h4_heading_is_flagged(self, tmp_path) -> None:
        from actor_factory.linter import lint_generated

        g = self._generate("pry-universal-scraper")
        readme = tmp_path / "README.md"
        readme.write_text(g.read("README.md") + "\n#### Deep heading\n")
        findings = lint_generated({**g.files, "README.md": readme})
        assert any("deeper than H3" in f for f in findings)

    def test_missing_h2_is_flagged(self, tmp_path) -> None:
        from actor_factory.linter import lint_generated

        g = self._generate("pry-universal-scraper")
        body = "\n".join(
            line for line in g.read("README.md").splitlines() if not line.startswith("## ")
        )
        readme = tmp_path / "README.md"
        readme.write_text(body)
        findings = lint_generated({**g.files, "README.md": readme})
        assert any("no H2 heading" in f for f in findings)

    def test_thin_readme_is_flagged(self, tmp_path) -> None:
        from actor_factory.linter import lint_generated

        g = self._generate("pry-universal-scraper")
        readme = tmp_path / "README.md"
        readme.write_text("# Thin\n\nToo short.\n")
        findings = lint_generated({**g.files, "README.md": readme})
        assert any("too thin" in f for f in findings)


# ── item 50: README how-to-use curl example ─────────────────────────────────


class TestReadmeHowToUse:
    def _readme(self, name: str = "pry-universal-scraper") -> str:
        return _render_readme(ALL_PRESETS[name])

    def test_has_how_to_use_section(self) -> None:
        assert "## How to use this Actor" in self._readme()

    def test_curl_uses_real_actor_id_and_runs_endpoint(self) -> None:
        spec = ALL_PRESETS["pry-universal-scraper"]
        readme = self._readme()
        assert f"https://api.apify.com/v2/acts/{spec.actor_id}/runs" in readme
        assert "acts/~run" not in readme

    def test_curl_line_continuations_are_single_backslash(self) -> None:
        readme = self._readme()
        curl_lines = [ln for ln in readme.splitlines() if ln.rstrip().endswith("\\")]
        assert curl_lines, "expected a multi-line curl example"
        for line in curl_lines:
            assert not line.rstrip().endswith("\\\\"), line

    def test_actor_family_link_uses_org_handle(self) -> None:
        readme = self._readme()
        assert "https://apify.com/rugmunchmedia" in readme
        assert "cryptorugmuncher" not in readme
