"""Pry - Apify Actor Factory: store-readiness linter.

Encodes Apify's actor quality-score categories and Store publishing
requirements as deterministic checks (docs: actors/publishing/quality-score,
actors/publishing/test, actors/publishing/actor-readme):

- RELIABILITY / daily-test survival: required fields MUST carry a prefill;
  prefill URLs must point at stable targets so the platform's automated
  run (default input -> Succeeded + non-empty dataset in 5 minutes) passes.
- EASE OF USE: every input field documented; description length for SEO.
- PRICING TRANSPARENCY: PPE events present, priced, documented in README.
- CONGRUENCY: primary event name and title terminology must appear across
  description, README and input schema.
- TRUSTWORTHINESS: memory limits declared (cost control + least surprise).

lint_actor(spec) returns a list of findings; empty list = store-ready.

Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
Licensed under MIT. See LICENSE.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC
#
# Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
# Licensed under MIT. See LICENSE.

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from actor_factory.spec import ActorSpec

MIN_DESCRIPTION_CHARS = 80
# Known-stable prefill targets for the daily automated default-input test.
# Keep in sync with presets.PREFILL_URLS (every host used there must appear).
STABLE_PREFILL_HOSTS = (
    "example.com",
    "example.org",
    "httpbin.org",
    "docs.apify.com",
    "api.coingecko.com",
    "api.github.com",
    "appexchange.salesforce.com",
    "apps.apple.com",
    "arxiv.org",
    "blog.rust-lang.org",
    "clinicaltrials.gov",
    "cryptorank.io",
    "defillama.com",
    "docs.python.org",
    "docs.stripe.com",
    "earthquake.usgs.gov",
    "en.wikipedia.org",
    "en.wikisource.org",
    "etherscan.io",
    "github.com",
    "hnrss.org",
    "ll.thespacedevs.com",
    "news.ycombinator.com",
    "nvd.nist.gov",
    "open-meteo.com",
    "openrouter.ai",
    "podcasts.apple.com",
    "polymarket.com",
    "pypi.org",
    "rdap.verisign.com",
    "sam.gov",
    "sanctionssearch.ofac.treas.gov",
    "store.steampowered.com",
    "support.apple.com",
    "techcrunch.com",
    "web.archive.org",
    "www.airnow.gov",
    "www.allrecipes.com",
    "www.amazon.com",
    "www.bbc.com",
    "www.bestbuy.com",
    "www.bing.com",
    "www.booking.com",
    "www.chargepoint.com",
    "www.cloudflare.com",
    "www.coingecko.com",
    "www.coursera.org",
    "www.courtlistener.com",
    "www.ecb.europa.eu",
    "www.eia.gov",
    "www.eventbrite.com",
    "www.facebook.com",
    "www.fda.gov",
    "www.fedex.com",
    "www.geico.com",
    "www.githubstatus.com",
    "www.google.com",
    "www.gov.uk",
    "www.grants.gov",
    "www.ikea.com",
    "www.indeed.com",
    "www.irs.gov",
    "www.kayak.com",
    "www.microsoft.com",
    "www.mozilla.org",
    "www.nike.com",
    "www.npmjs.com",
    "www.oddsportal.com",
    "www.opentable.com",
    "www.prnewswire.com",
    "www.producthunt.com",
    "www.psychologytoday.com",
    "www.python.org",
    "www.reddit.com",
    "www.reuters.com",
    "www.runpod.io",
    "www.sec.gov",
    "www.shopify.com",
    "www.sitemaps.org",
    "www.starbucks.com",
    "www.stratechery.com",
    "www.stubhub.com",
    "www.t-mobile.com",
    "www.theverge.com",
    "www.tiktok.com",
    "www.torproject.org",
    "www.trustpilot.com",
    "www.usaspending.gov",
    "www.uspto.gov",
    "www.wikipedia.org",
    "www.ycombinator.com",
    "www.yelp.com",
    "www.youtube.com",
    "www.zillow.com",
)


def lint_actor(spec: ActorSpec) -> list[str]:
    """Return store-readiness findings. Empty list = ready to publish."""
    findings: list[str] = []

    # ── Store listing copy: title / SEO lengths (docs: publishing fields) ──
    # Only the hand-written flagship overrides are held to the recommended
    # 40-50 / 140-156 range; derived copy for the long tail is clipped but
    # may fall short of the minimum, which the Store accepts.
    from actor_factory.store_listing import _OVERRIDES, build_listing

    if spec.name in _OVERRIDES:
        listing = build_listing(spec)
        for key, lo, hi in (
            ("title", 40, 50),
            ("seoTitle", 40, 50),
            ("seoDescription", 140, 156),
        ):
            length = len(listing[key])
            if not lo <= length <= hi:
                findings.append(
                    f"listing {key} length {length} outside recommended {lo}-{hi} chars"
                )

    # ── Ease of use / SEO ──
    if len(spec.description) < MIN_DESCRIPTION_CHARS:
        findings.append(
            f"description too short ({len(spec.description)} chars) for store SEO "
            f"- aim for >= {MIN_DESCRIPTION_CHARS}"
        )
    for f in spec.inputs:
        if not f.description:
            findings.append(f"input '{f.name}' has no description (ease-of-use)")
        if f.type == "array" and f.editor is None:
            findings.append(f"array input '{f.name}' should declare an editor")

    # ── Reliability: survive the platform's daily default-input test ──
    for f in spec.inputs:
        if f.required and f.prefill is None and f.default is None:
            findings.append(
                f"required input '{f.name}' has neither prefill nor default - "
                "the daily automated test runs DEFAULT INPUT only"
            )
    urls_field = next((f for f in spec.inputs if f.name == "urls"), None)
    if urls_field is not None and urls_field.prefill:
        for entry in urls_field.prefill:
            url = entry.get("url", "") if isinstance(entry, dict) else str(entry)
            host = url.split("/")[2] if "://" in url else ""
            if host not in STABLE_PREFILL_HOSTS:
                findings.append(
                    f"prefill URL '{url}' is not a known-stable target "
                    f"{STABLE_PREFILL_HOSTS} - the daily test will run it"
                )

    # ── Pricing transparency ──
    if not spec.pricing_events:
        findings.append("no PPE pricing events defined")
    for e in spec.pricing_events:
        if len(e.description) < 20:
            findings.append(f"event '{e.name}' description too thin for transparency")

    # ── Trustworthiness ──
    if spec.max_memory_mbytes == 0:
        findings.append("maxMemoryMbytes not set")

    # ── Congruency ──
    if spec.pricing_events:
        primary = spec.primary_event()
        # Generic action verbs appear in every event name ("page-scraped")
        # and need not recur in copy; DOMAIN NOUNS are the congruency signal.
        _verbs = {
            "scraped",
            "crawled",
            "checked",
            "parsed",
            "extracted",
            "captured",
            "taken",
            "harvested",
            "emitted",
            "audited",
            "scanned",
            "detected",
            "updated",
            "collected",
            "screened",
            "probed",
            "compared",
            "page",
            "pages",
            "set",
        }
        tokens = {
            t for t in re.findall(r"[a-z]+", primary.name.replace("-", " ")) if t not in _verbs
        }
        haystack = (spec.title + " " + spec.description).lower()
        # substring match so plurals ("opportunities") satisfy singular
        # event nouns ("opportunity")
        missing = [t for t in sorted(tokens) if t not in haystack and t[:-1] not in haystack]
        if missing:
            findings.append(
                f"congruency: primary event domain noun(s) {missing} absent "
                "from title/description - keep terminology aligned"
            )
    return findings


README_MIN_WORDS = 300  # docs.apify.com/actors/publishing/actor-readme
REQUIRED_README_SECTIONS = (
    "## What can this Actor do?",
    "## Tutorial",
    "## How much will it cost",
    "## Input reference",
    "## Output reference",
    "## FAQ",
    "## Support",
)


def lint_generated(files: dict[str, Any]) -> list[str]:
    """Lint the GENERATED package against Store best practices."""
    findings: list[str] = []
    readme = files["README.md"].read_text()

    # Length: docs say "aim for at least 300 words".
    words = len(readme.split())
    if words < README_MIN_WORDS:
        findings.append(f"README too thin ({words} words; docs recommend >= {README_MIN_WORDS})")

    # Required sections (H2 headings form the Store table of contents).
    for section in REQUIRED_README_SECTIONS:
        if section not in readme:
            findings.append(f"README missing '{section}' section")

    # H1 must not appear in the body (Store renders the actor name as H1);
    # the Store TOC is H2/H3 only, so H4+ is rejected as well.
    body_after_frontmatter = readme
    if body_after_frontmatter.count("\n# ") > 0:
        findings.append("README contains an extra H1 - use H2/H3 only")
    deep = [ln for ln in readme.split("\n") if re.match(r"^#{4,6}\s", ln)]
    if deep:
        findings.append(
            f"README has {len(deep)} heading(s) deeper than H3 - use H2/H3 only "
            f"(first: {deep[0][:60]!r})"
        )
    if not re.search(r"^##\s", readme, flags=re.MULTILINE):
        findings.append("README has no H2 heading - the Store TOC needs H2/H3")

    # JSON output example present (docs: show users what they get).
    if "```json" not in readme:
        findings.append("README missing JSON output example")

    schema = json_loads_safe(files["INPUT_SCHEMA.json"].read_text())
    if schema.get("type") != "object":
        findings.append("input schema root type must be object")

    # ── Store-publication hard requirements (platform-verified 2026-08-24) ──

    # Output schema file: REQUIRED for Apify Store publication; actor.json
    # must reference it by path (file-reference form matches the platform
    # validator's oneOf - embedded objects were rejected in live testing).
    if "output_schema.json" not in files:
        findings.append("missing output_schema.json (required for Store)")
    else:
        out = json_loads_safe(files["output_schema.json"].read_text())
        if out.get("actorOutputSchemaVersion") != 1:
            findings.append("output_schema.json missing actorOutputSchemaVersion: 1")
        props = out.get("properties") or {}
        if not any("{{links." in str(p.get("template", "")) for p in props.values()):
            findings.append("output schema properties lack {{links.*}} templates")
    actor_json = json_loads_safe(files["actor.json"].read_text())
    if actor_json.get("output") != "./output_schema.json":
        findings.append('actor.json output must be "./output_schema.json"')

    # Dataset schema: Console Output tab needs fields + an overview view.
    ds = json_loads_safe(files["dataset_schema.json"].read_text())
    if ds.get("actorSpecification") != 1:
        findings.append("dataset_schema.json missing actorSpecification: 1")
    if not (ds.get("fields") or {}).get("properties"):
        findings.append("dataset_schema.json has no field definitions")
    if "overview" not in (ds.get("views") or {}):
        findings.append("dataset_schema.json missing 'overview' view")

    # Dockerfile: playwright base image ships browsers; the plain python
    # image + `playwright install` pattern failed on the platform builder.
    dockerfile = files["Dockerfile"].read_text()
    if "actor-python-playwright" not in dockerfile:
        findings.append("Dockerfile must use apify/actor-python-playwright base image")
    if "playwright install" in dockerfile:
        findings.append("Dockerfile runs playwright install (base image already ships browsers)")
    if "apify-sdk" in dockerfile:
        findings.append(
            'Dockerfile installs nonexistent package "apify-sdk" (PyPI name is "apify")'
        )
    return findings


def json_loads_safe(text: str) -> dict[str, Any]:
    import json

    result: dict[str, Any] = json.loads(text)
    return result
