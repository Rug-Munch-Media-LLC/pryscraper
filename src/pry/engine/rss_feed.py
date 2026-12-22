"""Pry - shared RSS parsing for the news engines (private helpers only).

Bing News and Google News both answer an RSS document with the usual
``<item><title/><link/><description/></item>`` shape, so the parse lives here
once instead of in each engine. Every name is private: this module is a helper
library, not an engine.
"""

from __future__ import annotations

import html
import re

_ITEM = re.compile(r"<item>(.*?)</item>", re.I | re.S)
_TITLE = re.compile(r"<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", re.I | re.S)
_LINK = re.compile(r"<link>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</link>", re.I | re.S)
_DESC = re.compile(r"<description>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</description>", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")


def _text(fragment: str) -> str:
    return " ".join(html.unescape(_TAG.sub("", fragment or "")).split())


def _field(pattern: re.Pattern[str], item: str) -> str:
    match = pattern.search(item)
    return _text(match.group(1)) if match else ""


def _items(xml: str) -> list[dict[str, str]]:
    """``[{title, link, description}]`` from an RSS document, in feed order."""
    return [
        {
            "title": _field(_TITLE, item),
            "link": _field(_LINK, item),
            "description": _field(_DESC, item),
        }
        for item in _ITEM.findall(str(xml or ""))
    ]
