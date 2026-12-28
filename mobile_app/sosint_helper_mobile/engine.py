"""Core OSINT search workflows limited to public, indexed sources."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Iterable
from urllib.parse import quote_plus, urlparse, parse_qs
from urllib.request import Request, urlopen
from html.parser import HTMLParser
import re
import time


USER_AGENT = "Mozilla/5.0 (compatible; SosintHelperMobile/1.1; +https://github.com/sevakaka/sosint-helper)"
PLATFORMS = {
    "GitHub": "github.com",
    "Reddit": "reddit.com",
    "Instagram": "instagram.com",
    "TikTok": "tiktok.com",
    "X": "x.com",
    "YouTube": "youtube.com",
    "Twitch": "twitch.tv",
    "Telegram": "t.me",
}


class _DuckParser(HTMLParser):
    """Extract DDG HTML result cards while tolerating nested markup."""
    def __init__(self) -> None:
        super().__init__()
        self.items: list[dict[str, str]] = []
        self.depth = 0
        self.title_depth = 0
        self.snippet_depth = 0
        self.title: list[str] = []
        self.snippet: list[str] = []
        self.url = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = (a.get("class") or "").split()
        if self.depth == 0 and ("result" in classes or "web-result" in classes):
            self.depth = 1
            self.title, self.snippet, self.url = [], [], ""
        elif self.depth:
            if tag in ("div", "article", "section"):
                self.depth += 1
            if tag == "a" and "result__a" in classes:
                self.title_depth = 1
                self.url = a.get("href") or ""
            elif self.title_depth and tag in ("b", "strong", "span"):
                self.title_depth += 1
            if "result__snippet" in classes:
                self.snippet_depth = 1
            elif self.snippet_depth and tag in ("b", "strong", "span"):
                self.snippet_depth += 1

    def handle_data(self, data: str) -> None:
        if self.title_depth:
            self.title.append(data)
        if self.snippet_depth:
            self.snippet.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.title_depth:
            if tag == "a" and self.title_depth == 1:
                self.title_depth = 0
            elif tag in ("b", "strong", "span"):
                self.title_depth = max(1, self.title_depth - 1)
        if self.snippet_depth:
            if tag in ("div", "span") and self.snippet_depth == 1:
                self.snippet_depth = 0
            elif tag in ("b", "strong", "span"):
                self.snippet_depth = max(1, self.snippet_depth - 1)
        if self.depth and tag in ("div", "article", "section"):
            self.depth -= 1
            if self.depth == 0:
                title = " ".join("".join(self.title).split())
                snippet = " ".join("".join(self.snippet).split())
                url = _clean_url(self.url)
                if title and url:
                    self.items.append({"title": title, "url": url, "snippet": snippet})


def _clean_url(value: str) -> str:
    if value.startswith("//"):
        value = "https:" + value
    parsed = urlparse(value)
    if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
        value = parse_qs(parsed.query).get("uddg", [value])[0]
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""
    return value


def search_public_web(query: str, limit: int = 8) -> list[dict[str, str]]:
    query = query.strip()
    if not query:
        raise ValueError("Введите поисковый запрос.")
    limit = max(1, min(int(limit), 20))
    url = "https://html.duckduckgo.com/html/?q=" + quote_plus(query)
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=18) as response:
        html = response.read().decode("utf-8", errors="replace")
    parser = _DuckParser()
    parser.feed(html)
    return parser.items[:limit]


def _merge(results: Iterable[dict[str, str]], limit: int) -> list[dict[str, str]]:
    seen: set[str] = set()
    merged: list[dict[str, str]] = []
    for item in results:
        url = item.get("url", "")
        if not url or url in seen:
            continue
        seen.add(url)
        merged.append(item)
        if len(merged) >= limit:
            break
    return merged


def search_username(username: str, limit: int = 15) -> list[dict[str, str]]:
    """Find indexed public pages mentioning a handle; results are candidates, not identity proof."""
    handle = username.strip().lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9._-]{2,40}", handle):
        raise ValueError("Username должен содержать 2–40 символов: буквы, цифры, точку, _ или -.")
    queries = [f'"{handle}" username profile'] + [
        f'site:{domain} "{handle}"' for domain in PLATFORMS.values()
    ]
    return _search_many(queries, limit)


def search_telegram_public(query: str, limit: int = 12) -> list[dict[str, str]]:
    """Search only publicly indexed Telegram pages on t.me."""
    query = query.strip()
    if not query:
        raise ValueError("Укажи название канала, группы или ключевое слово.")
    return search_public_web(f'site:t.me "{query}"', limit)


def search_mentions(query: str, limit: int = 12) -> list[dict[str, str]]:
    """Search open-web mentions of a phrase or project."""
    return search_public_web(f'"{query.strip()}"', limit)


def _search_many(queries: list[str], limit: int) -> list[dict[str, str]]:
    collected: list[dict[str, str]] = []
    # A small worker pool speeds up independent public search queries.
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(search_public_web, q, min(limit, 5)) for q in queries]
        for future in as_completed(futures):
            try:
                collected.extend(future.result())
            except Exception:
                continue
    return _merge(collected, limit)


def build_report(kind: str, query: str, results: list[dict[str, str]]) -> dict:
    return {
        "app": "Sosint Helper Mobile",
        "report_version": 1,
        "created_unix": int(time.time()),
        "search_type": kind,
        "query": query,
        "result_count": len(results),
        "notice": "Только публично индексируемые источники. Совпадения не подтверждают личность или владение аккаунтом.",
        "results": results,
    }
