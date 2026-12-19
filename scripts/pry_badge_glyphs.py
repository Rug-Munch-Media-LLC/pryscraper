"""Glyph library for Pry store badges - bold geometric marks, one per concept.

Every glyph is drawn to read at 64 px: heavy strokes, filled accents, a
strong silhouette. ``draw_glyph`` is the only public entry point; each
concept is a private helper.

Part of Pry - https://git.rugmunch.io/RugMunchMedia/pryscraper
Licensed under MIT. See LICENSE.
"""

# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Rug Munch Media LLC

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL import ImageDraw

Color = tuple[int, int, int, int]


@dataclass(frozen=True)
class Glyph:
    """One glyph canvas: where to draw, how big, and in what colour."""

    draw: ImageDraw.ImageDraw
    size: float
    color: Color


# The badge accent every store icon uses; callers that need another colour
# construct a Glyph directly.
GLYPH_COLOR: Color = (200, 240, 75, 255)


def _w(s: float) -> int:
    """Stroke width that survives a downscale to 64 px."""
    return max(3, round(s * 0.30))


def _search(g: Glyph, cx: int, cy: int, s: float) -> None:
    r, w = s * 0.60, _w(s)
    g.draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=g.color, width=w)
    g.draw.line([cx + r * 0.68, cy + r * 0.68, cx + s, cy + s], fill=g.color, width=w + 3)


def _pulse(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.line(
        [
            (cx - s, cy),
            (cx - s * 0.55, cy),
            (cx - s * 0.28, cy - s * 0.62),
            (cx, cy + s * 0.72),
            (cx + s * 0.34, cy - s * 0.38),
            (cx + s * 0.58, cy),
            (cx + s, cy),
        ],
        fill=g.color,
        width=_w(s),
        joint="curve",
    )


def _chart(g: Glyph, cx: int, cy: int, s: float) -> None:
    base = cy + s * 0.85
    for i, h in enumerate((0.5, 1.0, 0.7, 1.25)):
        x = cx - s * 0.75 + i * s * 0.5
        g.draw.rectangle([x, base - s * h, x + s * 0.3, base], fill=g.color)


def _coin(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    r = s * 0.85
    g.draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=g.color, width=w)
    r2 = s * 0.42
    g.draw.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=g.color, width=max(2, w - 1))


def _document(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.rounded_rectangle(
        [cx - s * 0.68, cy - s, cx + s * 0.68, cy + s], radius=s * 0.18, outline=g.color, width=w
    )
    for i, frac in enumerate((0.55, 0.75, 0.4)):
        y = cy - s * 0.45 + i * s * 0.42
        g.draw.line(
            [cx - s * 0.38, y, cx - s * 0.38 + s * 0.76 * frac, y],
            fill=g.color,
            width=max(2, w - 1),
        )


def _shield(g: Glyph, cx: int, cy: int, s: float) -> None:
    pts = [
        (cx, cy - s),
        (cx + s * 0.85, cy - s * 0.6),
        (cx + s * 0.72, cy + s * 0.35),
        (cx, cy + s),
        (cx - s * 0.72, cy + s * 0.35),
        (cx - s * 0.85, cy - s * 0.6),
    ]
    g.draw.polygon(pts, outline=g.color, width=_w(s))
    g.draw.line(
        [
            (cx - s * 0.3, cy + s * 0.02),
            (cx - s * 0.05, cy + s * 0.26),
            (cx + s * 0.3, cy - s * 0.2),
        ],
        fill=g.color,
        width=max(3, _w(s) - 2),
        joint="curve",
    )


def _globe(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    r = s * 0.88
    g.draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=g.color, width=w)
    g.draw.line([cx - r, cy, cx + r, cy], fill=g.color, width=max(2, w - 1))
    g.draw.arc(
        [cx - r * 0.55, cy - r, cx + r * 0.55, cy + r], -90, 90, fill=g.color, width=max(2, w - 1)
    )
    g.draw.arc(
        [cx - r * 0.55, cy - r, cx + r * 0.55, cy + r], 90, 270, fill=g.color, width=max(2, w - 1)
    )


def _pin(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.ellipse([cx - s * 0.7, cy - s, cx + s * 0.7, cy + s * 0.4], fill=g.color)
    g.draw.polygon(
        [(cx - s * 0.42, cy + s * 0.1), (cx + s * 0.42, cy + s * 0.1), (cx, cy + s)], fill=g.color
    )
    g.draw.ellipse([cx - s * 0.2, cy - s * 0.5, cx + s * 0.2, cy - s * 0.1], fill=(0, 0, 0, 255))


def _tag(g: Glyph, cx: int, cy: int, s: float) -> None:
    pts = [
        (cx - s * 0.9, cy - s * 0.55),
        (cx + s * 0.2, cy - s * 0.9),
        (cx + s * 0.9, cy - s * 0.2),
        (cx + s * 0.2, cy + s * 0.9),
        (cx - s * 0.9, cy + s * 0.25),
    ]
    g.draw.polygon(pts, outline=g.color, width=_w(s))
    g.draw.ellipse([cx - s * 0.6, cy - s * 0.35, cx - s * 0.2, cy + s * 0.05], fill=g.color)


def _layers(g: Glyph, cx: int, cy: int, s: float) -> None:
    for i in range(3):
        y = cy - s * 0.55 + i * s * 0.5
        g.draw.line(
            [(cx - s * 0.85, y), (cx, y - s * 0.42), (cx + s * 0.85, y)],
            fill=g.color,
            width=_w(s),
            joint="curve",
        )


def _bell(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.arc(
        [cx - s * 0.72, cy - s * 0.85, cx + s * 0.72, cy + s * 0.55],
        180,
        360,
        fill=g.color,
        width=w,
    )
    g.draw.line([cx - s * 0.72, cy - s * 0.15, cx - s * 0.72, cy + s * 0.45], fill=g.color, width=w)
    g.draw.line([cx + s * 0.72, cy - s * 0.15, cx + s * 0.72, cy + s * 0.45], fill=g.color, width=w)
    g.draw.line([cx - s * 0.92, cy + s * 0.45, cx + s * 0.92, cy + s * 0.45], fill=g.color, width=w)
    g.draw.ellipse([cx - s * 0.18, cy + s * 0.6, cx + s * 0.18, cy + s * 0.95], fill=g.color)


def _database(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.ellipse(
        [cx - s * 0.8, cy - s * 0.95, cx + s * 0.8, cy - s * 0.45], outline=g.color, width=w
    )
    g.draw.line([cx - s * 0.8, cy - s * 0.7, cx - s * 0.8, cy + s * 0.7], fill=g.color, width=w)
    g.draw.line([cx + s * 0.8, cy - s * 0.7, cx + s * 0.8, cy + s * 0.7], fill=g.color, width=w)
    g.draw.arc(
        [cx - s * 0.8, cy + s * 0.45, cx + s * 0.8, cy + s * 0.95], 0, 180, fill=g.color, width=w
    )
    g.draw.arc(
        [cx - s * 0.8, cy - s * 0.2, cx + s * 0.8, cy + s * 0.3],
        0,
        180,
        fill=g.color,
        width=max(2, w - 1),
    )


def _star(g: Glyph, cx: int, cy: int, s: float) -> None:
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = s * (0.95 if i % 2 == 0 else 0.42)
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    g.draw.polygon(pts, fill=g.color)


def _eye(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.arc([cx - s, cy - s * 0.7, cx + s, cy + s * 0.7], 180, 360, fill=g.color, width=w)
    g.draw.arc([cx - s, cy - s * 0.7, cx + s, cy + s * 0.7], 0, 180, fill=g.color, width=w)
    g.draw.ellipse([cx - s * 0.32, cy - s * 0.32, cx + s * 0.32, cy + s * 0.32], fill=g.color)


def _clock(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    r = s * 0.9
    g.draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=g.color, width=w)
    g.draw.line([cx, cy, cx, cy - r * 0.6], fill=g.color, width=w)
    g.draw.line([cx, cy, cx + r * 0.5, cy + r * 0.28], fill=g.color, width=w)


def _chat(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.rounded_rectangle(
        [cx - s * 0.9, cy - s * 0.8, cx + s * 0.9, cy + s * 0.35], radius=s * 0.3, fill=g.color
    )
    g.draw.polygon(
        [
            (cx - s * 0.35, cy + s * 0.2),
            (cx - s * 0.6, cy + s * 0.95),
            (cx + s * 0.05, cy + s * 0.2),
        ],
        fill=g.color,
    )


def _rocket(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.polygon(
        [
            (cx, cy - s),
            (cx + s * 0.5, cy + s * 0.25),
            (cx, cy + s * 0.6),
            (cx - s * 0.5, cy + s * 0.25),
        ],
        fill=g.color,
    )
    g.draw.polygon(
        [(cx - s * 0.5, cy + s * 0.25), (cx - s * 0.9, cy + s), (cx - s * 0.15, cy + s * 0.6)],
        fill=g.color,
    )
    g.draw.polygon(
        [(cx + s * 0.5, cy + s * 0.25), (cx + s * 0.9, cy + s), (cx + s * 0.15, cy + s * 0.6)],
        fill=g.color,
    )
    g.draw.ellipse([cx - s * 0.2, cy - s * 0.35, cx + s * 0.2, cy + s * 0.05], fill=(0, 0, 0, 255))


def _link(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.rounded_rectangle(
        [cx - s * 0.95, cy - s * 0.32, cx + s * 0.1, cy + s * 0.32],
        radius=s * 0.32,
        outline=g.color,
        width=w,
    )
    g.draw.rounded_rectangle(
        [cx - s * 0.1, cy - s * 0.32, cx + s * 0.95, cy + s * 0.32],
        radius=s * 0.32,
        outline=g.color,
        width=w,
    )


def _key(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.ellipse(
        [cx - s * 0.95, cy - s * 0.6, cx - s * 0.2, cy + s * 0.15], outline=g.color, width=w
    )
    g.draw.line([cx - s * 0.45, cy - s * 0.05, cx + s * 0.95, cy + s * 0.75], fill=g.color, width=w)
    g.draw.line([cx + s * 0.35, cy + s * 0.45, cx + s * 0.6, cy + s * 0.2], fill=g.color, width=w)


def _flow(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    for i, dy in enumerate((-0.55, 0.15, 0.75)):
        x0 = cx - s * 0.9 + (s * 0.25 if i % 2 else 0)
        g.draw.line([x0, cy + s * dy, x0 + s * 1.1, cy + s * dy], fill=g.color, width=w)
        g.draw.polygon(
            [
                (x0 + s * 1.1, cy + s * (dy - 0.22)),
                (x0 + s * 1.5, cy + s * dy),
                (x0 + s * 1.1, cy + s * (dy + 0.22)),
            ],
            fill=g.color,
        )


def _percent(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.line([cx - s * 0.75, cy + s * 0.8, cx + s * 0.75, cy - s * 0.8], fill=g.color, width=w)
    g.draw.ellipse(
        [cx - s * 0.85, cy - s * 0.9, cx - s * 0.25, cy - s * 0.3], outline=g.color, width=w
    )
    g.draw.ellipse(
        [cx + s * 0.25, cy + s * 0.3, cx + s * 0.85, cy + s * 0.9], outline=g.color, width=w
    )


def _stack(g: Glyph, cx: int, cy: int, s: float) -> None:
    for i, wf in enumerate((1.0, 0.72, 0.44)):
        y = cy + s * 0.7 - i * s * 0.55
        half = s * wf
        g.draw.rounded_rectangle(
            [cx - half, y - s * 0.2, cx + half, y + s * 0.12], radius=s * 0.1, fill=g.color
        )


def _flame(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.polygon(
        [
            (cx, cy - s),
            (cx + s * 0.55, cy - s * 0.2),
            (cx + s * 0.6, cy + s * 0.45),
            (cx, cy + s * 0.95),
            (cx - s * 0.6, cy + s * 0.45),
            (cx - s * 0.4, cy - s * 0.35),
            (cx - s * 0.05, cy + s * 0.1),
        ],
        fill=g.color,
    )


def _cloud(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.ellipse([cx - s * 0.95, cy - s * 0.35, cx - s * 0.15, cy + s * 0.45], fill=g.color)
    g.draw.ellipse([cx - s * 0.45, cy - s * 0.8, cx + s * 0.45, cy + s * 0.3], fill=g.color)
    g.draw.ellipse([cx + s * 0.15, cy - s * 0.4, cx + s * 0.95, cy + s * 0.4], fill=g.color)
    g.draw.rectangle([cx - s * 0.6, cy + s * 0.1, cx + s * 0.6, cy + s * 0.45], fill=g.color)


def _bolt(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.polygon(
        [
            (cx + s * 0.25, cy - s),
            (cx - s * 0.65, cy + s * 0.2),
            (cx - s * 0.05, cy + s * 0.2),
            (cx - s * 0.25, cy + s),
            (cx + s * 0.65, cy - s * 0.2),
            (cx + s * 0.05, cy - s * 0.2),
        ],
        fill=g.color,
    )


def _book(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.rounded_rectangle(
        [cx - s * 0.9, cy - s * 0.9, cx + s * 0.9, cy + s * 0.9],
        radius=s * 0.15,
        outline=g.color,
        width=w,
    )
    g.draw.line([cx - s * 0.15, cy - s * 0.9, cx - s * 0.15, cy + s * 0.9], fill=g.color, width=w)
    for i in range(3):
        y = cy - s * 0.4 + i * s * 0.35
        g.draw.line([cx + s * 0.1, y, cx + s * 0.6, y], fill=g.color, width=max(2, w - 1))


def _cart(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.line(
        [
            cx - s * 0.95,
            cy - s * 0.8,
            cx - s * 0.55,
            cy - s * 0.8,
            cx - s * 0.25,
            cy + s * 0.35,
            cx + s * 0.8,
            cy + s * 0.35,
        ],
        fill=g.color,
        width=w,
        joint="curve",
    )
    g.draw.line([cx - s * 0.45, cy - s * 0.35, cx + s * 0.95, cy - s * 0.35], fill=g.color, width=w)
    g.draw.ellipse([cx - s * 0.35, cy + s * 0.55, cx - s * 0.05, cy + s * 0.85], fill=g.color)
    g.draw.ellipse([cx + s * 0.45, cy + s * 0.55, cx + s * 0.75, cy + s * 0.85], fill=g.color)


def _play(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.rounded_rectangle(
        [cx - s * 0.95, cy - s * 0.7, cx + s * 0.95, cy + s * 0.7], radius=s * 0.25, fill=g.color
    )
    g.draw.polygon(
        [(cx - s * 0.2, cy - s * 0.35), (cx + s * 0.38, cy), (cx - s * 0.2, cy + s * 0.35)],
        fill=(0, 0, 0, 255),
    )


def _rss(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.arc(
        [cx - s * 0.85, cy - s * 0.85, cx + s * 0.85, cy + s * 0.85],
        270,
        360,
        fill=g.color,
        width=w,
    )
    g.draw.arc(
        [cx - s * 0.5, cy - s * 0.5, cx + s * 0.85, cy + s * 0.85], 270, 360, fill=g.color, width=w
    )
    g.draw.ellipse([cx - s * 0.85, cy + s * 0.5, cx - s * 0.3, cy + s * 1.05], fill=g.color)


def _code(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.line(
        [cx - s * 0.35, cy - s * 0.8, cx - s * 0.95, cy, cx - s * 0.35, cy + s * 0.8],
        fill=g.color,
        width=w,
        joint="curve",
    )
    g.draw.line(
        [cx + s * 0.35, cy - s * 0.8, cx + s * 0.95, cy, cx + s * 0.35, cy + s * 0.8],
        fill=g.color,
        width=w,
        joint="curve",
    )
    g.draw.line([cx + s * 0.15, cy - s * 0.9, cx - s * 0.15, cy + s * 0.9], fill=g.color, width=w)


def _check(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.ellipse(
        [cx - s * 0.95, cy - s * 0.95, cx + s * 0.95, cy + s * 0.95], outline=g.color, width=w
    )
    g.draw.line(
        [cx - s * 0.45, cy, cx - s * 0.05, cy + s * 0.42, cx + s * 0.5, cy - s * 0.4],
        fill=g.color,
        width=w,
        joint="curve",
    )


def _mic(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.rounded_rectangle(
        [cx - s * 0.32, cy - s * 0.95, cx + s * 0.32, cy + s * 0.25], radius=s * 0.32, fill=g.color
    )
    g.draw.arc(
        [cx - s * 0.6, cy - s * 0.3, cx + s * 0.6, cy + s * 0.6], 0, 180, fill=g.color, width=w
    )
    g.draw.line([cx, cy + s * 0.6, cx, cy + s * 0.95], fill=g.color, width=w)


def _trophy(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.polygon(
        [
            (cx - s * 0.55, cy - s * 0.9),
            (cx + s * 0.55, cy - s * 0.9),
            (cx + s * 0.35, cy + s * 0.1),
            (cx - s * 0.35, cy + s * 0.1),
        ],
        outline=g.color,
        width=w,
    )
    g.draw.arc(
        [cx - s * 0.95, cy - s * 0.8, cx - s * 0.35, cy - s * 0.1], 90, 270, fill=g.color, width=w
    )
    g.draw.arc(
        [cx + s * 0.35, cy - s * 0.8, cx + s * 0.95, cy - s * 0.1], -90, 90, fill=g.color, width=w
    )
    g.draw.line([cx, cy + s * 0.1, cx, cy + s * 0.55], fill=g.color, width=w)
    g.draw.line([cx - s * 0.4, cy + s * 0.9, cx + s * 0.4, cy + s * 0.9], fill=g.color, width=w)
    g.draw.line([cx - s * 0.2, cy + s * 0.55, cx - s * 0.2, cy + s * 0.9], fill=g.color, width=w)
    g.draw.line([cx + s * 0.2, cy + s * 0.55, cx + s * 0.2, cy + s * 0.9], fill=g.color, width=w)


def _pill(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.rounded_rectangle(
        [cx - s * 0.9, cy - s * 0.42, cx + s * 0.9, cy + s * 0.42], radius=s * 0.42, fill=g.color
    )
    g.draw.line(
        [cx - s * 0.1, cy - s * 0.42, cx - s * 0.1, cy + s * 0.42], fill=(0, 0, 0, 255), width=_w(s)
    )


def _bulb(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.ellipse(
        [cx - s * 0.75, cy - s * 0.95, cx + s * 0.75, cy + s * 0.35], outline=g.color, width=w
    )
    g.draw.line([cx - s * 0.3, cy + s * 0.4, cx - s * 0.3, cy + s * 0.9], fill=g.color, width=w)
    g.draw.line([cx + s * 0.3, cy + s * 0.4, cx + s * 0.3, cy + s * 0.9], fill=g.color, width=w)
    g.draw.line([cx - s * 0.3, cy + s * 0.9, cx + s * 0.3, cy + s * 0.9], fill=g.color, width=w)


def _gamepad(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.rounded_rectangle(
        [cx - s * 0.95, cy - s * 0.45, cx + s * 0.95, cy + s * 0.6],
        radius=s * 0.5,
        outline=g.color,
        width=_w(s),
    )
    g.draw.line([cx - s * 0.55, cy, cx - s * 0.15, cy], fill=g.color, width=_w(s))
    g.draw.line(
        [cx - s * 0.35, cy - s * 0.2, cx - s * 0.35, cy + s * 0.2], fill=g.color, width=_w(s)
    )
    g.draw.ellipse([cx + s * 0.2, cy - s * 0.22, cx + s * 0.5, cy + s * 0.08], fill=g.color)


def _fork(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.ellipse(
        [cx - s * 0.2, cy - s * 0.95, cx + s * 0.2, cy - s * 0.55], outline=g.color, width=_w(s)
    )
    g.draw.ellipse(
        [cx + s * 0.45, cy - s * 0.95, cx + s * 0.85, cy - s * 0.55], outline=g.color, width=_w(s)
    )
    g.draw.line([cx, cy - s * 0.75, cx, cy + s * 0.95], fill=g.color, width=_w(s))
    g.draw.line(
        [cx - s * 0.65, cy + s * 0.95, cx - s * 0.65, cy - s * 0.2, cx - s * 0.45, cy - s * 0.75],
        fill=g.color,
        width=_w(s),
        joint="curve",
    )
    g.draw.line(
        [cx - s * 0.65, cy + s * 0.95, cx - s * 0.2, cy + s * 0.95], fill=g.color, width=_w(s)
    )


def _receipt(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.polygon(
        [
            (cx - s * 0.65, cy - s),
            (cx + s * 0.65, cy - s),
            (cx + s * 0.65, cy + s * 0.8),
            (cx + s * 0.32, cy + s * 0.55),
            (cx, cy + s * 0.85),
            (cx - s * 0.32, cy + s * 0.55),
            (cx - s * 0.65, cy + s * 0.8),
        ],
        outline=g.color,
        width=w,
    )
    for i in range(3):
        y = cy - s * 0.55 + i * s * 0.35
        g.draw.line([cx - s * 0.35, y, cx + s * 0.35, y], fill=g.color, width=max(2, w - 1))


def _bank(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.polygon(
        [(cx, cy - s * 0.95), (cx + s * 0.95, cy - s * 0.4), (cx - s * 0.95, cy - s * 0.4)],
        fill=g.color,
    )
    for i in range(4):
        x = cx - s * 0.72 + i * s * 0.48
        g.draw.line([x, cy - s * 0.2, x, cy + s * 0.5], fill=g.color, width=w)
    g.draw.line([cx - s * 0.95, cy + s * 0.75, cx + s * 0.95, cy + s * 0.75], fill=g.color, width=w)


def _branch(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    for yy in (-0.75, 0.0, 0.75):
        g.draw.ellipse(
            [
                cx - s * 0.85 - w,
                cy + s * yy - s * 0.22,
                cx - s * 0.85 + w * 2,
                cy + s * yy + s * 0.22,
            ],
            fill=g.color,
        )
        g.draw.ellipse(
            [
                cx + s * 0.55 - w,
                cy + s * yy - s * 0.22,
                cx + s * 0.55 + w * 2,
                cy + s * yy + s * 0.22,
            ],
            fill=g.color,
        )
    g.draw.line([cx - s * 0.72, cy - s * 0.75, cx - s * 0.72, cy + s * 0.75], fill=g.color, width=w)
    g.draw.line([cx - s * 0.72, cy - s * 0.4, cx + s * 0.55, cy - s * 0.4], fill=g.color, width=w)
    g.draw.line([cx - s * 0.72, cy + s * 0.4, cx + s * 0.55, cy + s * 0.4], fill=g.color, width=w)


def _cube(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.polygon(
        [
            (cx, cy - s),
            (cx + s * 0.85, cy - s * 0.5),
            (cx + s * 0.85, cy + s * 0.5),
            (cx, cy + s),
            (cx - s * 0.85, cy + s * 0.5),
            (cx - s * 0.85, cy - s * 0.5),
        ],
        outline=g.color,
        width=w,
    )
    g.draw.line([cx, cy, cx + s * 0.85, cy - s * 0.5], fill=g.color, width=w)
    g.draw.line([cx, cy, cx - s * 0.85, cy - s * 0.5], fill=g.color, width=w)
    g.draw.line([cx, cy, cx, cy + s], fill=g.color, width=w)


def _megaphone(g: Glyph, cx: int, cy: int, s: float) -> None:
    g.draw.polygon(
        [
            (cx - s * 0.8, cy - s * 0.35),
            (cx + s * 0.25, cy - s * 0.85),
            (cx + s * 0.25, cy + s * 0.35),
            (cx - s * 0.8, cy + s * 0.05),
        ],
        fill=g.color,
    )
    g.draw.rectangle([cx + s * 0.25, cy - s * 0.55, cx + s * 0.5, cy + s * 0.1], fill=g.color)
    g.draw.line(
        [cx - s * 0.5, cy + s * 0.1, cx - s * 0.35, cy + s * 0.85], fill=g.color, width=_w(s)
    )
    g.draw.arc(
        [cx + s * 0.4, cy - s * 0.9, cx + s * 1.2, cy + s * 0.6],
        -55,
        55,
        fill=g.color,
        width=max(2, _w(s) - 1),
    )


def _phone(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.rounded_rectangle(
        [cx - s * 0.5, cy - s * 0.95, cx + s * 0.5, cy + s * 0.95],
        radius=s * 0.2,
        outline=g.color,
        width=w,
    )
    g.draw.line(
        [cx - s * 0.18, cy - s * 0.72, cx + s * 0.18, cy - s * 0.72],
        fill=g.color,
        width=max(2, w - 1),
    )
    g.draw.ellipse([cx - s * 0.1, cy + s * 0.6, cx + s * 0.1, cy + s * 0.8], fill=g.color)


def _box(g: Glyph, cx: int, cy: int, s: float) -> None:
    w = _w(s)
    g.draw.rectangle(
        [cx - s * 0.85, cy - s * 0.55, cx + s * 0.85, cy + s * 0.9], outline=g.color, width=w
    )
    g.draw.rectangle([cx - s * 0.85, cy - s * 0.55, cx, cy - s * 0.9], outline=g.color, width=w)
    g.draw.rectangle([cx, cy - s * 0.55, cx + s * 0.85, cy - s * 0.9], outline=g.color, width=w)
    g.draw.line([cx, cy - s * 0.9, cx, cy - s * 0.55], fill=g.color, width=w)


_GLYPHS = {
    "search": _search,
    "pulse": _pulse,
    "chart": _chart,
    "coin": _coin,
    "document": _document,
    "shield": _shield,
    "globe": _globe,
    "pin": _pin,
    "tag": _tag,
    "layers": _layers,
    "bell": _bell,
    "database": _database,
    "star": _star,
    "eye": _eye,
    "clock": _clock,
    "chat": _chat,
    "rocket": _rocket,
    "link": _link,
    "key": _key,
    "flow": _flow,
    "percent": _percent,
    "stack": _stack,
    "flame": _flame,
    "cloud": _cloud,
    "bolt": _bolt,
    "book": _book,
    "cart": _cart,
    "play": _play,
    "rss": _rss,
    "code": _code,
    "check": _check,
    "mic": _mic,
    "trophy": _trophy,
    "pill": _pill,
    "bulb": _bulb,
    "gamepad": _gamepad,
    "fork": _fork,
    "receipt": _receipt,
    "bank": _bank,
    "branch": _branch,
    "cube": _cube,
    "megaphone": _megaphone,
    "phone": _phone,
    "box": _box,
}


def draw_glyph(kind: str, d: ImageDraw.ImageDraw, cx: int, cy: int, s: int) -> None:
    """Draw the glyph ``kind`` centred at (cx, cy); ``s`` is its half-size in px."""
    _GLYPHS.get(kind, _search)(Glyph(d, s, GLYPH_COLOR), cx, cy, s)
