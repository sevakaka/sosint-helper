"""Compatibility wrapper shared by the Kivy app and the CLI search engine.

Keep one implementation of provider fallback and HTML/XML parsing so the APK
does not silently use an older DuckDuckGo-only parser.
"""
from __future__ import annotations

from .engine import search_public_web as _search_public_web


def search_public_web(query: str, limit: int = 8) -> list[dict[str, str]]:
    return _search_public_web(query, limit)
