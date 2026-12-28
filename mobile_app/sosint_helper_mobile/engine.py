"""Public-source OSINT search workflows."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from typing import Iterable
from urllib.parse import quote_plus, urlparse, parse_qs, unquote
from urllib.request import Request, urlopen
import re
import time

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36 SosintHelper/1.2"
PLATFORMS = {
    "GitHub": "github.com", "Reddit": "reddit.com", "Instagram": "instagram.com",
    "TikTok": "tiktok.com", "X": "x.com", "YouTube": "youtube.com",
    "Twitch": "twitch.tv", "Telegram": "t.me",
}


class _SearchParser(HTMLParser):
    """Extract result anchors by their classes, independent of card nesting."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[dict[str, str]] = []
        self.link: str | None = None
        self.link_text: list[str] = []
        self.link_depth = 0
        self.snippet_depth = 0
        self.snippet_tag: str | None = None
        self.snippet_text: list[str] = []
        self.pending: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        classes = set((a.get("class") or "").split())
        if tag == "a" and classes.intersection({"result__a", "result-link", "result__url"}):
            self.link = a.get("href") or ""
            self.link_text = []
            self.link_depth = 1
        elif self.link_depth:
            if tag not in {"br", "img", "meta", "input"}:
                self.link_depth += 1
        if classes.intersection({"result__snippet", "result-snippet", "result__description"}):
            self.snippet_depth = 1
            self.snippet_tag = tag
            self.snippet_text = []
        elif self.snippet_depth and tag not in {"br", "img", "meta", "input"}:
            self.snippet_depth += 1

    def handle_data(self, data: str) -> None:
        if self.link_depth:
            self.link_text.append(data)
        if self.snippet_depth:
            self.snippet_text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.link_depth:
            if tag == "a" and self.link_depth == 1:
                title = " ".join("".join(self.link_text).split())
                url = _clean_url(self.link or "")
                if title and url:
                    self.pending = {"title": title, "url": url, "snippet": ""}
                    self.items.append(self.pending)
                self.link = None
                self.link_depth = 0
                self.link_text = []
            else:
                self.link_depth = max(1, self.link_depth - 1)
        if self.snippet_depth:
            if tag == self.snippet_tag and self.snippet_depth == 1:
                snippet = " ".join("".join(self.snippet_text).split())
                if self.items and not self.items[-1]["snippet"]:
                    self.items[-1]["snippet"] = snippet
                self.snippet_depth = 0
                self.snippet_tag = None
            else:
                self.snippet_depth = max(1, self.snippet_depth - 1)


def _clean_url(value: str) -> str:
    value = unquote(value.strip())
    if value.startswith("//"):
        value = "https:" + value
    parsed = urlparse(value)
    if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
        value = parse_qs(parsed.query).get("uddg", [value])[0]
        parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""
    if parsed.netloc.endswith("duckduckgo.com"):
        return ""
    return value


def search_public_web(query: str, limit: int = 8) -> list[dict[str, str]]:
    query = query.strip()
    if not query:
        raise ValueError("Введите поисковый запрос.")
    limit = max(1, min(int(limit), 20))
    endpoints = [
        "https://html.duckduckgo.com/html/?q=" + quote_plus(query),
        "https://lite.duckduckgo.com/lite/?q=" + quote_plus(query),
    ]
    last_error: Exception | None = None
    for url in endpoints:
        try:
            req = Request(url, headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Language": "en-US,en;q=0.8",
            })
            with urlopen(req, timeout=18) as response:
                html = response.read().decode("utf-8", errors="replace")
            parser = _SearchParser()
            parser.feed(html)
            results = _dedupe(parser.items, limit)
            if results:
                return results
            # Empty parse can mean an anti-bot page; try the alternate endpoint.
            last_error = RuntimeError("Поисковик не вернул распознаваемые результаты.")
        except Exception as exc:
            last_error = exc
    if last_error:
        raise RuntimeError(f"Поиск временно недоступен: {last_error}") from last_error
    return []


def _dedupe(items: Iterable[dict[str, str]], limit: int) -> list[dict[str, str]]:
    seen: set[str] = set()
    output: list[dict[str, str]] = []
    for item in items:
        url = item.get("url", "")
        if url and url not in seen:
            seen.add(url)
            output.append(item)
            if len(output) >= limit:
                break
    return output


def search_username(username: str, limit: int = 15) -> list[dict[str, str]]:
    handle = username.strip().lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9._-]{2,40}", handle):
        raise ValueError("Username: 2–40 символов, буквы, цифры, точка, _ или -.")
    queries = [f'"{handle}" profile'] + [f'site:{domain} {handle}' for domain in PLATFORMS.values()]
    return _search_many(queries, limit)


def search_telegram_public(query: str, limit: int = 12) -> list[dict[str, str]]:
    query = query.strip()
    if not query:
        raise ValueError("Укажи название канала, группы или ключевое слово.")
    # No exact-phrase quotes: search engines often index Telegram titles as separate terms.
    queries = [
        f"site:t.me {query}",
        f"site:telegram.me {query}",
        f"Telegram channels groups {query}",
    ]
    found = _search_many(queries, limit * 2)
    telegram = [
        item for item in found
        if (urlparse(item["url"]).hostname or "").lower() in {"t.me", "www.t.me", "telegram.me", "www.telegram.me"}
    ]
    # If the index returns directory pages rather than t.me URLs, retain those clearly labelled as Telegram.
    return _dedupe(telegram or [
        item for item in found
        if "telegram" in (item["title"] + " " + item["url"]).lower()
    ], limit)


def search_mentions(query: str, limit: int = 12) -> list[dict[str, str]]:
    query = query.strip()
    if not query:
        raise ValueError("Укажи фразу для поиска.")
    return search_public_web(f'"{query}"', limit)


def _search_many(queries: list[str], limit: int) -> list[dict[str, str]]:
    collected: list[dict[str, str]] = []
    successful_queries = 0
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=min(4, len(queries))) as pool:
        futures = [pool.submit(search_public_web, q, min(limit, 8)) for q in queries]
        for future in as_completed(futures):
            try:
                collected.extend(future.result())
                successful_queries += 1
            except Exception as exc:
                errors.append(str(exc))
    if successful_queries == 0 and errors:
        raise RuntimeError("Все поисковые запросы завершились ошибкой. " + errors[0])
    return _dedupe(collected, limit)


def build_report(kind: str, query: str, results: list[dict[str, str]]) -> dict:
    return {
        "app": "Sosint Helper Mobile", "report_version": 1,
        "created_unix": int(time.time()), "search_type": kind, "query": query,
        "result_count": len(results),
        "notice": "Только публично индексируемые источники. Совпадения не подтверждают личность или владение аккаунтом.",
        "results": results,
    }
