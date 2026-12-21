"""Apify Store listing copy per actor - title, SEO title, SEO description.

The Store card shows a title and a one-line description; Google shows the
SEO pair instead. All three are derived from the preset (title, description,
category) so every actor gets a distinct, search-shaped listing without a
109-row hand table, and the few flagship actors get hand-written copy via
``_OVERRIDES``.

Docs: docs.apify.com/actors/publishing (title 40-50 chars, SEO title 40-50,
SEO description 140-156).

Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
Licensed under MIT. See LICENSE.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from actor_factory.spec import ActorSpec

_TITLE_MAX = 50
_SEO_TITLE_MAX = 50
_SEO_DESC_MAX = 156

# Hand-written copy for the flagship actors: the ones a buyer lands on first.
_OVERRIDES: dict[str, dict[str, str]] = {
    "pry-universal-scraper": {
        "title": "Universal Web Scraper - Any Page to Clean Markdown",
        "seoTitle": "Universal Web Scraper - Any Page to Markdown",
        "seoDescription": (
            "Scrape any URL to clean markdown or JSON with a 12-tier adaptive "
            "anti-bot chain. No proxy setup, no per-site code, pay per page, "
            "no subscription."
        ),
    },
    "pry-site-crawler": {
        "title": "Website Crawler - Whole Site to LLM-Ready Corpus",
        "seoTitle": "Website Crawler - Site to LLM-Ready Corpus",
        "seoDescription": (
            "Crawl a whole site from seed URLs into a clean, deduplicated "
            "markdown corpus for RAG and fine-tuning. Depth and page caps, "
            "pay per page crawled."
        ),
    },
    "pry-llm-corpus-builder": {
        "title": "LLM Corpus Builder - Website to Training Text",
        "seoTitle": "LLM Corpus Builder - Site to Training Text",
        "seoDescription": (
            "Turn any website into a clean, deduplicated LLM corpus: crawl, "
            "extract, normalise. Ready for RAG or fine-tuning. Pay per "
            "document, no setup."
        ),
    },
    "pry-document-parser": {
        "title": "Document Parser - PDF, DOCX and Images to Text",
        "seoTitle": "Document Parser - PDF and DOCX to Clean Text",
        "seoDescription": (
            "Parse PDF, DOCX and image documents into clean text and tables, "
            "even behind bot walls. One row per document, pay per document, "
            "no subscription fees."
        ),
    },
    "pry-lead-harvester": {
        "title": "Lead Harvester - Business Contacts from Any Site",
        "seoTitle": "Lead Harvester - Business Contacts from Sites",
        "seoDescription": (
            "Harvest publicly listed business contacts - emails, phones, "
            "socials - from any website into a clean lead list. Pay per "
            "domain, no subscription."
        ),
    },
    "pry-seo-site-auditor": {
        "title": "SEO Site Auditor - Full-Site Audit Behind Walls",
        "seoTitle": "SEO Site Auditor - Full-Site Audit at Scale",
        "seoDescription": (
            "Crawl every page of a site and audit titles, meta, links, "
            "structured data and more - even behind anti-bot walls. "
            "Pay per page, no subscription."
        ),
    },
    "pry-price-watcher": {
        "title": "Price Watcher - E-commerce Price Tracking",
        "seoTitle": "Price Watcher - E-commerce Price Tracking",
        "seoDescription": (
            "Track product prices across storefronts with JS-rendered pages "
            "and structured data first. One row per product, pay per product, "
            "no subscription."
        ),
    },
    "pry-news-feed-monitor": {
        "title": "News Feed Monitor - RSS and Full-Text Alerts",
        "seoTitle": "News Feed Monitor - RSS Plus Full-Text Feeds",
        "seoDescription": (
            "Watch news sites and blogs through RSS discovery plus full-text "
            "extraction behind bot defenses. One row per article, pay per "
            "article scraped."
        ),
    },
    "pry-screenshot-capture": {
        "title": "Screenshot Capture - Any URL, Even Behind WAFs",
        "seoTitle": "Screenshot Capture - Any URL, Even Behind WAFs",
        "seoDescription": (
            "Render one PNG per URL with Playwright and Chromium, surviving "
            "anti-bot walls most screenshot tools fail on. Pay per capture, "
            "no subscription."
        ),
    },
    "pry-change-monitor": {
        "title": "Change Monitor - Watch Any URL for Content Changes",
        "seoTitle": "Change Monitor - Watch Any URL for Changes",
        "seoDescription": (
            "Watch URLs for content changes with SimHash near-duplicate "
            "detection: what changed, when, and by how much. Pay per check, "
            "no subscription fees."
        ),
    },
}


def _clip(text: str, limit: int) -> str:
    """``text`` cut to ``limit`` chars on a word boundary."""
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:-")
    return cut + "…"


def _title(spec: ActorSpec) -> str:
    """Store title: the actor's name, punchy and search-shaped."""
    override = _OVERRIDES.get(spec.name)
    if override is not None:
        return _clip(override["title"], _TITLE_MAX)
    return spec.title.removeprefix("Pry ")


def _seo_title(spec: ActorSpec) -> str:
    """SEO title (<=50 chars): the actor's job plus the platform qualifier."""
    override = _OVERRIDES.get(spec.name)
    if override is not None:
        return _clip(override["seoTitle"], _SEO_TITLE_MAX)
    return _clip(f"{spec.title.removeprefix('Pry ')} - Apify Actor", _SEO_TITLE_MAX)


def _seo_description(spec: ActorSpec) -> str:
    """SEO description (<=156 chars): the value line, then the payment model."""
    override = _OVERRIDES.get(spec.name)
    if override is not None:
        return _clip(override["seoDescription"], _SEO_DESC_MAX)
    return _clip(spec.description, _SEO_DESC_MAX)


def build_listing(spec: ActorSpec) -> dict[str, str]:
    """The Store copy for one actor: title, seoTitle and seoDescription."""
    return {
        "title": _title(spec),
        "seoTitle": _seo_title(spec),
        "seoDescription": _seo_description(spec),
    }
