"""Pry store icon generator - black tile, lime mark, per-actor glyph.

Renders the Apify store-card badge (512 + 256) for every preset actor: a
deep-black rounded tile with the Pry corner fold, a lime glyph chosen from
the actor's title, and the actor's own short topic label. Deterministic:
the same preset always renders the same badge.

Usage:
    python3 scripts/gen_actor_icons.py                 # write every badge
    python3 scripts/gen_actor_icons.py --limit 6 --out512 /tmp/x --out256 /tmp/y

Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
Licensed under MIT. See LICENSE.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC

from __future__ import annotations

import argparse
import glob
import json
import os

from PIL import Image, ImageDraw, ImageFont
from pry_badge_glyphs import draw_glyph

LIME = (200, 240, 75, 255)
LIME_HOT = (223, 255, 106, 255)
LIME_DIM = (143, 174, 47, 255)
INK = (7, 11, 19, 255)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# (needle in title or name, glyph concept) - first match wins, so the most
# specific needles come first and the generic ones last.
_GLYPH_RULES: tuple[tuple[str, str], ...] = (
    # domain nouns first - an action word ("monitor", "watch") never wins
    ("cve", "shield"),
    ("advisory", "shield"),
    ("ssl", "shield"),
    ("cert", "shield"),
    ("gdpr", "shield"),
    ("cookie", "shield"),
    ("sanction", "shield"),
    ("token-safety", "shield"),
    ("court", "document"),
    ("docket", "document"),
    ("legislation", "document"),
    ("pdf", "document"),
    ("invoice", "receipt"),
    ("receipt", "receipt"),
    ("arxiv", "book"),
    ("paper", "book"),
    ("research", "book"),
    ("course", "book"),
    ("knowledge", "book"),
    ("recipe", "fork"),
    ("menu", "fork"),
    ("restaurant", "fork"),
    ("fda", "pill"),
    ("pharma", "pill"),
    ("clinical", "pill"),
    ("provider", "pill"),
    ("health", "pill"),
    ("insurance", "shield"),
    ("esg", "check"),
    ("scorecard", "check"),
    ("accessibility", "check"),
    ("sec-filings", "bank"),
    ("usaspending", "bank"),
    ("patent", "bulb"),
    ("startup", "bulb"),
    ("funding", "bulb"),
    ("producthunt", "rocket"),
    ("space", "rocket"),
    ("launch", "rocket"),
    ("crypto", "coin"),
    ("token", "coin"),
    ("defi", "coin"),
    ("whale", "coin"),
    ("stablecoin", "coin"),
    ("nft", "coin"),
    ("yield", "percent"),
    ("rate", "percent"),
    ("market", "chart"),
    ("fx", "chart"),
    ("stock", "chart"),
    ("tvl", "chart"),
    ("odds", "trophy"),
    ("rank", "trophy"),
    ("app-store", "star"),
    ("review", "star"),
    ("gas-fee", "flame"),
    ("electricity", "bolt"),
    ("ev-station", "bolt"),
    ("tariff", "receipt"),
    ("utility", "bolt"),
    ("telecom", "phone"),
    ("shipment", "box"),
    ("supplier", "branch"),
    ("grant", "trophy"),
    ("scholarship", "trophy"),
    ("ngo", "trophy"),
    ("tender", "receipt"),
    ("procurement", "receipt"),
    ("property", "pin"),
    ("hotel", "pin"),
    ("flight", "pin"),
    ("maps", "pin"),
    ("local", "pin"),
    ("lead", "pin"),
    ("directory", "stack"),
    ("jobs", "branch"),
    ("event-listings", "clock"),
    ("ticket", "tag"),
    ("deal", "tag"),
    ("inventory", "tag"),
    ("price", "tag"),
    ("pricing", "tag"),
    ("gpu", "cube"),
    ("package", "cube"),
    ("npm", "cube"),
    ("pypi", "cube"),
    ("catalog", "layers"),
    ("aggregator", "layers"),
    ("multi", "layers"),
    ("corpus", "layers"),
    ("llm", "layers"),
    ("forum", "chat"),
    ("discussion", "chat"),
    ("sentiment", "chat"),
    ("podcast", "mic"),
    ("youtube", "play"),
    ("steam", "gamepad"),
    ("game", "gamepad"),
    ("release", "bell"),
    ("rss", "rss"),
    ("feed", "rss"),
    ("newsletter", "rss"),
    ("news", "document"),
    ("blog", "document"),
    ("changelog", "document"),
    ("docs", "document"),
    ("api", "code"),
    ("github", "code"),
    ("json", "code"),
    ("tech-stack", "code"),
    ("parser", "document"),
    ("dataset", "database"),
    ("archive", "database"),
    ("wayback", "clock"),
    ("history", "clock"),
    ("schedule", "clock"),
    ("unlock", "clock"),
    ("screenshot", "eye"),
    ("finder", "eye"),
    ("intel", "eye"),
    ("radar", "eye"),
    ("discovery", "eye"),
    ("ad-intel", "megaphone"),
    ("seo", "link"),
    ("backlink", "link"),
    ("link", "link"),
    ("social", "link"),
    ("sitemap", "branch"),
    ("domain", "globe"),
    ("rdap", "globe"),
    ("crawl", "globe"),
    ("weather", "cloud"),
    ("air-quality", "cloud"),
    ("earthquake", "pulse"),
    ("status", "pulse"),
    ("alert", "pulse"),
    ("change", "pulse"),
    ("uptime", "pulse"),
    ("search", "search"),
    ("serp", "search"),
    ("scraper", "search"),
    ("universal", "search"),
)

# Words that carry no topic - dropped from the badge label.
_STOP = {
    "pry",
    "monitor",
    "watch",
    "watcher",
    "tracker",
    "finder",
    "extractor",
    "miner",
    "aggregator",
    "crawler",
    "scanner",
    "auditor",
    "parser",
    "detector",
    "collector",
    "builder",
    "lister",
    "checker",
    "harvester",
    "capture",
    "scraper",
    "diff",
    "data",
    "the",
    "and",
}


def _pick_glyph(text: str) -> str:
    """Glyph concept for ``text``; ``search`` when nothing matches."""
    low = text.lower()
    for needle, kind in _GLYPH_RULES:
        if needle in low:
            return kind
    return "search"


def _glyph_kind(name: str, title: str) -> str:
    """The title's concept, falling back to the actor name's."""
    from_title = _pick_glyph(title)
    return from_title if from_title != "search" else _pick_glyph(name)


def _short_label(name: str) -> str:
    """Two topic words of the actor name, uppercase (e.g. ``FX RATE``)."""
    words = [w for w in name.removeprefix("pry-").split("-") if w and w not in _STOP]
    return " ".join(words[:2]).upper() or "PRY"


def _font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def _fit(
    d: ImageDraw.ImageDraw, text: str, path: str, size: int, max_w: float
) -> ImageFont.FreeTypeFont:
    """Largest font at or below ``size`` whose ``text`` fits ``max_w`` px."""
    while size > 12:
        f = _font(path, size)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return _font(path, 12)


def _fold(d: ImageDraw.ImageDraw, size: int, sc: float, pad: int) -> None:
    """The Pry corner fold: a cut top-right corner with a lime triangle."""
    cut, inset = int(96 * sc), int(18 * sc)
    x, y = size - pad - inset, pad + inset
    d.polygon([(x - cut, y), (x, y), (x, y + cut)], fill=LIME_HOT)
    d.polygon(
        [(x - cut * 0.72, y + inset), (x - inset, y + inset), (x - inset, y + cut * 0.72)], fill=INK
    )


def _ticks(d: ImageDraw.ImageDraw, size: int, sc: float, pad: int) -> None:
    """Two short lime brackets, top-left - the 'framed' look that reads at 64 px."""
    span, tw = int(58 * sc), max(2, int(6 * sc))
    x, y = pad + int(48 * sc), pad + int(48 * sc)
    d.line([(x, y), (x + span, y)], fill=LIME_HOT, width=tw)
    d.line([(x, y), (x, y + span)], fill=LIME_HOT, width=tw)


def _accent(d: ImageDraw.ImageDraw, name: str, size: int, sc: float, pad: int) -> None:
    """Deterministic accent dots (bottom-left) so no two actors read alike."""
    n = 1 + sum(name.encode()) % 3
    r, gap = int(7 * sc), int(24 * sc)
    x, y = pad + int(52 * sc), size - pad - int(52 * sc)
    for i in range(n):
        cx = x + i * gap
        if i == 0:
            d.ellipse([cx - r, y - r, cx + r, y + r], fill=LIME_HOT)
        else:
            d.ellipse([cx - r, y - r, cx + r, y + r], outline=LIME_DIM, width=max(2, int(3 * sc)))


def _label(d: ImageDraw.ImageDraw, text: str, size: int, sc: float) -> None:
    f = _fit(d, text, FONT_MONO, int(38 * sc), size * 0.72)
    d.text(
        ((size - d.textlength(text, font=f)) / 2, int(size * 0.775)), text, font=f, fill=LIME_DIM
    )


def _render(name: str, title: str, size: int) -> Image.Image:
    """Render one badge at ``size`` px (square, RGBA)."""
    sc = size / 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad, rad = int(10 * sc), int(112 * sc)
    d.rounded_rectangle([pad, pad, size - pad, size - pad], radius=rad, fill=INK)
    d.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=rad,
        outline=(200, 240, 75, 70),
        width=max(2, int(3 * sc)),
    )
    _ticks(d, size, sc, pad)
    _fold(d, size, sc, pad)
    draw_glyph(_glyph_kind(name, title), d, size // 2, int(size * 0.46), int(size * 0.23), LIME)
    _label(d, _short_label(name), size, sc)
    _accent(d, name, size, sc, pad)
    return img


def _load_presets(repo_root: str) -> list[dict]:
    """Every preset row from ``actor_factory/presets/*.json`` (sorted, stable)."""
    rows: list[dict] = []
    for f in sorted(glob.glob(os.path.join(repo_root, "actor_factory/presets/*.json"))):
        with open(f) as fh:
            rows.extend(json.load(fh))
    return rows


def _render_all(rows: list[dict], out512: str, out256: str, limit: int | None = None) -> list[str]:
    """Render 512 + 256 badges for every row; returns the written 256 paths."""
    written: list[str] = []
    for it in rows[:limit] if limit else rows:
        hi = _render(it["name"], it["title"], 512)
        lo = hi.resize((256, 256), Image.LANCZOS)
        hi.save(os.path.join(out512, it["name"] + ".png"), optimize=True)
        p256 = os.path.join(out256, it["name"] + ".png")
        lo.save(p256, optimize=True)
        written.append(p256)
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description="Render Pry Apify store icons (512 + 256).")
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--out512", default=None)
    ap.add_argument("--out256", default=None)
    ap.add_argument("--limit", type=int, default=None, help="render only the first N (preview)")
    args = ap.parse_args()
    out512 = args.out512 or os.path.join(args.repo, "assets/actors/icons/badge-512")
    out256 = args.out256 or os.path.join(args.repo, "assets/actors/icons/badge-256")
    os.makedirs(out512, exist_ok=True)
    os.makedirs(out256, exist_ok=True)
    written = _render_all(_load_presets(args.repo), out512, out256, args.limit)
    brand = _render("pry", "Pry", 512)
    brand.save(os.path.join(out512, "pry.png"), optimize=True)
    brand.resize((256, 256), Image.LANCZOS).save(os.path.join(out256, "pry.png"), optimize=True)
    print(f"rendered {len(written)} badge(s) + brand into {out256} (and 512 twins into {out512})")


if __name__ == "__main__":
    main()
