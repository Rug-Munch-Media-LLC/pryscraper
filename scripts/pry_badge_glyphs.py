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
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL import ImageDraw

Color = tuple[int, int, int, int]


def _w(s: float) -> int:
    """Stroke width that survives a downscale to 64 px."""
    return max(3, round(s * 0.30))


def _search(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    r, w = s * 0.60, _w(s)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w)
    d.line([cx + r * 0.68, cy + r * 0.68, cx + s, cy + s], fill=c, width=w + 3)


def _pulse(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.line(
        [
            (cx - s, cy),
            (cx - s * 0.55, cy),
            (cx - s * 0.28, cy - s * 0.62),
            (cx, cy + s * 0.72),
            (cx + s * 0.34, cy - s * 0.38),
            (cx + s * 0.58, cy),
            (cx + s, cy),
        ],
        fill=c,
        width=_w(s),
        joint="curve",
    )


def _chart(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    base = cy + s * 0.85
    for i, h in enumerate((0.5, 1.0, 0.7, 1.25)):
        x = cx - s * 0.75 + i * s * 0.5
        d.rectangle([x, base - s * h, x + s * 0.3, base], fill=c)


def _coin(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    r = s * 0.85
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w)
    r2 = s * 0.42
    d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=c, width=max(2, w - 1))


def _document(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.rounded_rectangle(
        [cx - s * 0.68, cy - s, cx + s * 0.68, cy + s], radius=s * 0.18, outline=c, width=w
    )
    for i, frac in enumerate((0.55, 0.75, 0.4)):
        y = cy - s * 0.45 + i * s * 0.42
        d.line([cx - s * 0.38, y, cx - s * 0.38 + s * 0.76 * frac, y], fill=c, width=max(2, w - 1))


def _shield(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    pts = [
        (cx, cy - s),
        (cx + s * 0.85, cy - s * 0.6),
        (cx + s * 0.72, cy + s * 0.35),
        (cx, cy + s),
        (cx - s * 0.72, cy + s * 0.35),
        (cx - s * 0.85, cy - s * 0.6),
    ]
    d.polygon(pts, outline=c, width=_w(s))
    d.line(
        [
            (cx - s * 0.3, cy + s * 0.02),
            (cx - s * 0.05, cy + s * 0.26),
            (cx + s * 0.3, cy - s * 0.2),
        ],
        fill=c,
        width=max(3, _w(s) - 2),
        joint="curve",
    )


def _globe(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    r = s * 0.88
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w)
    d.line([cx - r, cy, cx + r, cy], fill=c, width=max(2, w - 1))
    d.arc([cx - r * 0.55, cy - r, cx + r * 0.55, cy + r], -90, 90, fill=c, width=max(2, w - 1))
    d.arc([cx - r * 0.55, cy - r, cx + r * 0.55, cy + r], 90, 270, fill=c, width=max(2, w - 1))


def _pin(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.ellipse([cx - s * 0.7, cy - s, cx + s * 0.7, cy + s * 0.4], fill=c)
    d.polygon([(cx - s * 0.42, cy + s * 0.1), (cx + s * 0.42, cy + s * 0.1), (cx, cy + s)], fill=c)
    d.ellipse([cx - s * 0.2, cy - s * 0.5, cx + s * 0.2, cy - s * 0.1], fill=(0, 0, 0, 255))


def _tag(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    pts = [
        (cx - s * 0.9, cy - s * 0.55),
        (cx + s * 0.2, cy - s * 0.9),
        (cx + s * 0.9, cy - s * 0.2),
        (cx + s * 0.2, cy + s * 0.9),
        (cx - s * 0.9, cy + s * 0.25),
    ]
    d.polygon(pts, outline=c, width=_w(s))
    d.ellipse([cx - s * 0.6, cy - s * 0.35, cx - s * 0.2, cy + s * 0.05], fill=c)


def _layers(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    for i in range(3):
        y = cy - s * 0.55 + i * s * 0.5
        d.line(
            [(cx - s * 0.85, y), (cx, y - s * 0.42), (cx + s * 0.85, y)],
            fill=c,
            width=_w(s),
            joint="curve",
        )


def _bell(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.arc([cx - s * 0.72, cy - s * 0.85, cx + s * 0.72, cy + s * 0.55], 180, 360, fill=c, width=w)
    d.line([cx - s * 0.72, cy - s * 0.15, cx - s * 0.72, cy + s * 0.45], fill=c, width=w)
    d.line([cx + s * 0.72, cy - s * 0.15, cx + s * 0.72, cy + s * 0.45], fill=c, width=w)
    d.line([cx - s * 0.92, cy + s * 0.45, cx + s * 0.92, cy + s * 0.45], fill=c, width=w)
    d.ellipse([cx - s * 0.18, cy + s * 0.6, cx + s * 0.18, cy + s * 0.95], fill=c)


def _database(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.ellipse([cx - s * 0.8, cy - s * 0.95, cx + s * 0.8, cy - s * 0.45], outline=c, width=w)
    d.line([cx - s * 0.8, cy - s * 0.7, cx - s * 0.8, cy + s * 0.7], fill=c, width=w)
    d.line([cx + s * 0.8, cy - s * 0.7, cx + s * 0.8, cy + s * 0.7], fill=c, width=w)
    d.arc([cx - s * 0.8, cy + s * 0.45, cx + s * 0.8, cy + s * 0.95], 0, 180, fill=c, width=w)
    d.arc(
        [cx - s * 0.8, cy - s * 0.2, cx + s * 0.8, cy + s * 0.3],
        0,
        180,
        fill=c,
        width=max(2, w - 1),
    )


def _star(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = s * (0.95 if i % 2 == 0 else 0.42)
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=c)


def _eye(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.arc([cx - s, cy - s * 0.7, cx + s, cy + s * 0.7], 180, 360, fill=c, width=w)
    d.arc([cx - s, cy - s * 0.7, cx + s, cy + s * 0.7], 0, 180, fill=c, width=w)
    d.ellipse([cx - s * 0.32, cy - s * 0.32, cx + s * 0.32, cy + s * 0.32], fill=c)


def _clock(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    r = s * 0.9
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=w)
    d.line([cx, cy, cx, cy - r * 0.6], fill=c, width=w)
    d.line([cx, cy, cx + r * 0.5, cy + r * 0.28], fill=c, width=w)


def _chat(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.rounded_rectangle(
        [cx - s * 0.9, cy - s * 0.8, cx + s * 0.9, cy + s * 0.35], radius=s * 0.3, fill=c
    )
    d.polygon(
        [
            (cx - s * 0.35, cy + s * 0.2),
            (cx - s * 0.6, cy + s * 0.95),
            (cx + s * 0.05, cy + s * 0.2),
        ],
        fill=c,
    )


def _rocket(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.polygon(
        [
            (cx, cy - s),
            (cx + s * 0.5, cy + s * 0.25),
            (cx, cy + s * 0.6),
            (cx - s * 0.5, cy + s * 0.25),
        ],
        fill=c,
    )
    d.polygon(
        [(cx - s * 0.5, cy + s * 0.25), (cx - s * 0.9, cy + s), (cx - s * 0.15, cy + s * 0.6)],
        fill=c,
    )
    d.polygon(
        [(cx + s * 0.5, cy + s * 0.25), (cx + s * 0.9, cy + s), (cx + s * 0.15, cy + s * 0.6)],
        fill=c,
    )
    d.ellipse([cx - s * 0.2, cy - s * 0.35, cx + s * 0.2, cy + s * 0.05], fill=(0, 0, 0, 255))


def _link(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.rounded_rectangle(
        [cx - s * 0.95, cy - s * 0.32, cx + s * 0.1, cy + s * 0.32],
        radius=s * 0.32,
        outline=c,
        width=w,
    )
    d.rounded_rectangle(
        [cx - s * 0.1, cy - s * 0.32, cx + s * 0.95, cy + s * 0.32],
        radius=s * 0.32,
        outline=c,
        width=w,
    )


def _key(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.ellipse([cx - s * 0.95, cy - s * 0.6, cx - s * 0.2, cy + s * 0.15], outline=c, width=w)
    d.line([cx - s * 0.45, cy - s * 0.05, cx + s * 0.95, cy + s * 0.75], fill=c, width=w)
    d.line([cx + s * 0.35, cy + s * 0.45, cx + s * 0.6, cy + s * 0.2], fill=c, width=w)


def _flow(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    for i, dy in enumerate((-0.55, 0.15, 0.75)):
        x0 = cx - s * 0.9 + (s * 0.25 if i % 2 else 0)
        d.line([x0, cy + s * dy, x0 + s * 1.1, cy + s * dy], fill=c, width=w)
        d.polygon(
            [
                (x0 + s * 1.1, cy + s * (dy - 0.22)),
                (x0 + s * 1.5, cy + s * dy),
                (x0 + s * 1.1, cy + s * (dy + 0.22)),
            ],
            fill=c,
        )


def _percent(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.line([cx - s * 0.75, cy + s * 0.8, cx + s * 0.75, cy - s * 0.8], fill=c, width=w)
    d.ellipse([cx - s * 0.85, cy - s * 0.9, cx - s * 0.25, cy - s * 0.3], outline=c, width=w)
    d.ellipse([cx + s * 0.25, cy + s * 0.3, cx + s * 0.85, cy + s * 0.9], outline=c, width=w)


def _stack(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    for i, wf in enumerate((1.0, 0.72, 0.44)):
        y = cy + s * 0.7 - i * s * 0.55
        half = s * wf
        d.rounded_rectangle(
            [cx - half, y - s * 0.2, cx + half, y + s * 0.12], radius=s * 0.1, fill=c
        )


def _flame(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.polygon(
        [
            (cx, cy - s),
            (cx + s * 0.55, cy - s * 0.2),
            (cx + s * 0.6, cy + s * 0.45),
            (cx, cy + s * 0.95),
            (cx - s * 0.6, cy + s * 0.45),
            (cx - s * 0.4, cy - s * 0.35),
            (cx - s * 0.05, cy + s * 0.1),
        ],
        fill=c,
    )


def _cloud(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.ellipse([cx - s * 0.95, cy - s * 0.35, cx - s * 0.15, cy + s * 0.45], fill=c)
    d.ellipse([cx - s * 0.45, cy - s * 0.8, cx + s * 0.45, cy + s * 0.3], fill=c)
    d.ellipse([cx + s * 0.15, cy - s * 0.4, cx + s * 0.95, cy + s * 0.4], fill=c)
    d.rectangle([cx - s * 0.6, cy + s * 0.1, cx + s * 0.6, cy + s * 0.45], fill=c)


def _bolt(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.polygon(
        [
            (cx + s * 0.25, cy - s),
            (cx - s * 0.65, cy + s * 0.2),
            (cx - s * 0.05, cy + s * 0.2),
            (cx - s * 0.25, cy + s),
            (cx + s * 0.65, cy - s * 0.2),
            (cx + s * 0.05, cy - s * 0.2),
        ],
        fill=c,
    )


def _book(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.rounded_rectangle(
        [cx - s * 0.9, cy - s * 0.9, cx + s * 0.9, cy + s * 0.9],
        radius=s * 0.15,
        outline=c,
        width=w,
    )
    d.line([cx - s * 0.15, cy - s * 0.9, cx - s * 0.15, cy + s * 0.9], fill=c, width=w)
    for i in range(3):
        y = cy - s * 0.4 + i * s * 0.35
        d.line([cx + s * 0.1, y, cx + s * 0.6, y], fill=c, width=max(2, w - 1))


def _cart(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.line(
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
        fill=c,
        width=w,
        joint="curve",
    )
    d.line([cx - s * 0.45, cy - s * 0.35, cx + s * 0.95, cy - s * 0.35], fill=c, width=w)
    d.ellipse([cx - s * 0.35, cy + s * 0.55, cx - s * 0.05, cy + s * 0.85], fill=c)
    d.ellipse([cx + s * 0.45, cy + s * 0.55, cx + s * 0.75, cy + s * 0.85], fill=c)


def _play(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.rounded_rectangle(
        [cx - s * 0.95, cy - s * 0.7, cx + s * 0.95, cy + s * 0.7], radius=s * 0.25, fill=c
    )
    d.polygon(
        [(cx - s * 0.2, cy - s * 0.35), (cx + s * 0.38, cy), (cx - s * 0.2, cy + s * 0.35)],
        fill=(0, 0, 0, 255),
    )


def _rss(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.arc([cx - s * 0.85, cy - s * 0.85, cx + s * 0.85, cy + s * 0.85], 270, 360, fill=c, width=w)
    d.arc([cx - s * 0.5, cy - s * 0.5, cx + s * 0.85, cy + s * 0.85], 270, 360, fill=c, width=w)
    d.ellipse([cx - s * 0.85, cy + s * 0.5, cx - s * 0.3, cy + s * 1.05], fill=c)


def _code(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.line(
        [cx - s * 0.35, cy - s * 0.8, cx - s * 0.95, cy, cx - s * 0.35, cy + s * 0.8],
        fill=c,
        width=w,
        joint="curve",
    )
    d.line(
        [cx + s * 0.35, cy - s * 0.8, cx + s * 0.95, cy, cx + s * 0.35, cy + s * 0.8],
        fill=c,
        width=w,
        joint="curve",
    )
    d.line([cx + s * 0.15, cy - s * 0.9, cx - s * 0.15, cy + s * 0.9], fill=c, width=w)


def _check(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.ellipse([cx - s * 0.95, cy - s * 0.95, cx + s * 0.95, cy + s * 0.95], outline=c, width=w)
    d.line(
        [cx - s * 0.45, cy, cx - s * 0.05, cy + s * 0.42, cx + s * 0.5, cy - s * 0.4],
        fill=c,
        width=w,
        joint="curve",
    )


def _mic(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.rounded_rectangle(
        [cx - s * 0.32, cy - s * 0.95, cx + s * 0.32, cy + s * 0.25], radius=s * 0.32, fill=c
    )
    d.arc([cx - s * 0.6, cy - s * 0.3, cx + s * 0.6, cy + s * 0.6], 0, 180, fill=c, width=w)
    d.line([cx, cy + s * 0.6, cx, cy + s * 0.95], fill=c, width=w)


def _trophy(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.polygon(
        [
            (cx - s * 0.55, cy - s * 0.9),
            (cx + s * 0.55, cy - s * 0.9),
            (cx + s * 0.35, cy + s * 0.1),
            (cx - s * 0.35, cy + s * 0.1),
        ],
        outline=c,
        width=w,
    )
    d.arc([cx - s * 0.95, cy - s * 0.8, cx - s * 0.35, cy - s * 0.1], 90, 270, fill=c, width=w)
    d.arc([cx + s * 0.35, cy - s * 0.8, cx + s * 0.95, cy - s * 0.1], -90, 90, fill=c, width=w)
    d.line([cx, cy + s * 0.1, cx, cy + s * 0.55], fill=c, width=w)
    d.line([cx - s * 0.4, cy + s * 0.9, cx + s * 0.4, cy + s * 0.9], fill=c, width=w)
    d.line([cx - s * 0.2, cy + s * 0.55, cx - s * 0.2, cy + s * 0.9], fill=c, width=w)
    d.line([cx + s * 0.2, cy + s * 0.55, cx + s * 0.2, cy + s * 0.9], fill=c, width=w)


def _pill(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.rounded_rectangle(
        [cx - s * 0.9, cy - s * 0.42, cx + s * 0.9, cy + s * 0.42], radius=s * 0.42, fill=c
    )
    d.line(
        [cx - s * 0.1, cy - s * 0.42, cx - s * 0.1, cy + s * 0.42], fill=(0, 0, 0, 255), width=_w(s)
    )


def _bulb(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.ellipse([cx - s * 0.75, cy - s * 0.95, cx + s * 0.75, cy + s * 0.35], outline=c, width=w)
    d.line([cx - s * 0.3, cy + s * 0.4, cx - s * 0.3, cy + s * 0.9], fill=c, width=w)
    d.line([cx + s * 0.3, cy + s * 0.4, cx + s * 0.3, cy + s * 0.9], fill=c, width=w)
    d.line([cx - s * 0.3, cy + s * 0.9, cx + s * 0.3, cy + s * 0.9], fill=c, width=w)


def _gamepad(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.rounded_rectangle(
        [cx - s * 0.95, cy - s * 0.45, cx + s * 0.95, cy + s * 0.6],
        radius=s * 0.5,
        outline=c,
        width=_w(s),
    )
    d.line([cx - s * 0.55, cy, cx - s * 0.15, cy], fill=c, width=_w(s))
    d.line([cx - s * 0.35, cy - s * 0.2, cx - s * 0.35, cy + s * 0.2], fill=c, width=_w(s))
    d.ellipse([cx + s * 0.2, cy - s * 0.22, cx + s * 0.5, cy + s * 0.08], fill=c)


def _fork(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.ellipse([cx - s * 0.2, cy - s * 0.95, cx + s * 0.2, cy - s * 0.55], outline=c, width=_w(s))
    d.ellipse([cx + s * 0.45, cy - s * 0.95, cx + s * 0.85, cy - s * 0.55], outline=c, width=_w(s))
    d.line([cx, cy - s * 0.75, cx, cy + s * 0.95], fill=c, width=_w(s))
    d.line(
        [cx - s * 0.65, cy + s * 0.95, cx - s * 0.65, cy - s * 0.2, cx - s * 0.45, cy - s * 0.75],
        fill=c,
        width=_w(s),
        joint="curve",
    )
    d.line([cx - s * 0.65, cy + s * 0.95, cx - s * 0.2, cy + s * 0.95], fill=c, width=_w(s))


def _receipt(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.polygon(
        [
            (cx - s * 0.65, cy - s),
            (cx + s * 0.65, cy - s),
            (cx + s * 0.65, cy + s * 0.8),
            (cx + s * 0.32, cy + s * 0.55),
            (cx, cy + s * 0.85),
            (cx - s * 0.32, cy + s * 0.55),
            (cx - s * 0.65, cy + s * 0.8),
        ],
        outline=c,
        width=w,
    )
    for i in range(3):
        y = cy - s * 0.55 + i * s * 0.35
        d.line([cx - s * 0.35, y, cx + s * 0.35, y], fill=c, width=max(2, w - 1))


def _bank(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.polygon(
        [(cx, cy - s * 0.95), (cx + s * 0.95, cy - s * 0.4), (cx - s * 0.95, cy - s * 0.4)], fill=c
    )
    for i in range(4):
        x = cx - s * 0.72 + i * s * 0.48
        d.line([x, cy - s * 0.2, x, cy + s * 0.5], fill=c, width=w)
    d.line([cx - s * 0.95, cy + s * 0.75, cx + s * 0.95, cy + s * 0.75], fill=c, width=w)


def _branch(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    for yy in (-0.75, 0.0, 0.75):
        d.ellipse(
            [
                cx - s * 0.85 - w,
                cy + s * yy - s * 0.22,
                cx - s * 0.85 + w * 2,
                cy + s * yy + s * 0.22,
            ],
            fill=c,
        )
        d.ellipse(
            [
                cx + s * 0.55 - w,
                cy + s * yy - s * 0.22,
                cx + s * 0.55 + w * 2,
                cy + s * yy + s * 0.22,
            ],
            fill=c,
        )
    d.line([cx - s * 0.72, cy - s * 0.75, cx - s * 0.72, cy + s * 0.75], fill=c, width=w)
    d.line([cx - s * 0.72, cy - s * 0.4, cx + s * 0.55, cy - s * 0.4], fill=c, width=w)
    d.line([cx - s * 0.72, cy + s * 0.4, cx + s * 0.55, cy + s * 0.4], fill=c, width=w)


def _cube(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.polygon(
        [
            (cx, cy - s),
            (cx + s * 0.85, cy - s * 0.5),
            (cx + s * 0.85, cy + s * 0.5),
            (cx, cy + s),
            (cx - s * 0.85, cy + s * 0.5),
            (cx - s * 0.85, cy - s * 0.5),
        ],
        outline=c,
        width=w,
    )
    d.line([cx, cy, cx + s * 0.85, cy - s * 0.5], fill=c, width=w)
    d.line([cx, cy, cx - s * 0.85, cy - s * 0.5], fill=c, width=w)
    d.line([cx, cy, cx, cy + s], fill=c, width=w)


def _megaphone(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    d.polygon(
        [
            (cx - s * 0.8, cy - s * 0.35),
            (cx + s * 0.25, cy - s * 0.85),
            (cx + s * 0.25, cy + s * 0.35),
            (cx - s * 0.8, cy + s * 0.05),
        ],
        fill=c,
    )
    d.rectangle([cx + s * 0.25, cy - s * 0.55, cx + s * 0.5, cy + s * 0.1], fill=c)
    d.line([cx - s * 0.5, cy + s * 0.1, cx - s * 0.35, cy + s * 0.85], fill=c, width=_w(s))
    d.arc(
        [cx + s * 0.4, cy - s * 0.9, cx + s * 1.2, cy + s * 0.6],
        -55,
        55,
        fill=c,
        width=max(2, _w(s) - 1),
    )


def _phone(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.rounded_rectangle(
        [cx - s * 0.5, cy - s * 0.95, cx + s * 0.5, cy + s * 0.95],
        radius=s * 0.2,
        outline=c,
        width=w,
    )
    d.line(
        [cx - s * 0.18, cy - s * 0.72, cx + s * 0.18, cy - s * 0.72], fill=c, width=max(2, w - 1)
    )
    d.ellipse([cx - s * 0.1, cy + s * 0.6, cx + s * 0.1, cy + s * 0.8], fill=c)


def _box(d: ImageDraw.ImageDraw, cx: int, cy: int, s: float, c: Color) -> None:
    w = _w(s)
    d.rectangle([cx - s * 0.85, cy - s * 0.55, cx + s * 0.85, cy + s * 0.9], outline=c, width=w)
    d.rectangle([cx - s * 0.85, cy - s * 0.55, cx, cy - s * 0.9], outline=c, width=w)
    d.rectangle([cx, cy - s * 0.55, cx + s * 0.85, cy - s * 0.9], outline=c, width=w)
    d.line([cx, cy - s * 0.9, cx, cy - s * 0.55], fill=c, width=w)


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


def draw_glyph(kind: str, d: ImageDraw.ImageDraw, cx: int, cy: int, s: int, color: Color) -> None:
    """Draw the glyph ``kind`` centred at (cx, cy); ``s`` is its half-size in px."""
    _GLYPHS.get(kind, _search)(d, cx, cy, s, color)
