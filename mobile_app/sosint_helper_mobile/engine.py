"""Public-source OSINT search workflows with multiple search providers."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from html import unescape
from html.parser import HTMLParser
from typing import Iterable
from urllib.parse import quote_plus, urlparse, parse_qs, unquote
from urllib.request import Request, urlopen
from xml.etree import ElementTree
import re
import time

USER_AGENT = "Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36"
PLATFORMS = {
    "GitHub": "github.com", "Reddit": "reddit.com", "Instagram": "instagram.com",
    "TikTok": "tiktok.com", "X": "x.com", "YouTube": "youtube.com",
    "Twitch": "twitch.tv", "Telegram": "t.me",
}


class _SearchParser(HTMLParser):
    """Extract DuckDuckGo result anchors without depending on result-card nesting."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[dict[str, str]] = []
        self.capture: str | None = None
        self.depth = 0
        self.href = ""
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        if tag == "a" and classes.intersection({"result__a", "result-link"}):
            self.capture = "title"
            self.depth = 1
            self.href = attrs_dict.get("href") or ""
            self.text = []
        elif self.capture and tag not in {"br", "img", "meta", "input"}:
            self.depth += 1

    def handle_data(self, data: str) -> None:
        if self.capture == "title":
            self.text.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self.capture == "title":
            if tag == "a" and self.depth == 1:
                title = " ".join("".join(self.text).split())
                url = _clean_url(self.href)
                if title and url:
                    self.items.append({"title": title, "url": url, "snippet": ""})
                self.capture = None
                self.depth = 0
            else:
                self.depth = max(1, self.depth - 1)


def _clean_url(value: str) -> str:
    value = unescape(unquote(value.strip()))
    if value.startswith("//"):
        value = "https:" + value
    parsed = urlparse(value)
    if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
        value = parse_qs(parsed.query).get("uddg", [value])[0]
        parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return ""
    if parsed.netloc.endswith("duckduckgo.com") or parsed.netloc.endswith("bing.com"):
        return ""
    return value


def _fetch(url: str, accept: str = "text/html,application/xhtml+xml,application/rss+xml") -> str:
    request = Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": accept,
        "Accept-Language": "en-US,en;q=0.9,ru;q=0.7",
        "Cache-Control": "no-cache",
    })
    with urlopen(request, timeout=18) as response:
        body = response.read()
        charset = response.headers.get_content_charset() or "utf-8"
    return body.decode(charset, errors="replace")


def _search_duckduckgo(query: str, endpoint: str) -> list[dict[str, str]]:
    html = _fetch(endpoint + quote_plus(query))
    parser = _SearchParser()
    parser.feed(html)
    return _dedupe(parser.items, 20)


def _search_bing_rss(query: str) -> list[dict[str, str]]:
    """Bing RSS is XML, so it does not depend on a fragile HTML layout."""
    xml_text = _fetch(
        "https://www.bing.com/search?format=rss&q=" + quote_plus(query),
        "application/rss+xml,application/xml,text/xml,*/*",
    )
    root = ElementTree.fromstring(xml_text)
    results: list[dict[str, str]] = []
    for item in root.findall(".//item"):
        title = " ".join(unescape(item.findtext("title") or "").split())
        url = _clean_url(item.findtext("link") or "")
        snippet = " ".join(unescape(item.findtext("description") or "").split())
        if title and url:
            results.append({"title": title, "url": url, "snippet": snippet})
    return _dedupe(results, 20)


def search_public_web(query: str, limit: int = 8) -> list[dict[str, str]]:
    query = query.strip()
    if not query:
        raise ValueError("Введите поисковый запрос.")
    limit = max(1, min(int(limit), 20))
    providers = [
        ("DuckDuckGo HTML", lambda: _search_duckduckgo(query, "https://html.duckduckgo.com/html/?q=")),
        ("DuckDuckGo Lite", lambda: _search_duckduckgo(query, "https://lite.duckduckgo.com/lite/?q=")),
        ("Bing RSS", lambda: _search_bing_rss(query)),
    ]
    errors: list[str] = []
    for name, search in providers:
        try:
            results = search()
            if results:
                return results[:limit]
            errors.append(f"{name}: поисковик вернул 0 распознанных ссылок")
        except Exception as exc:
            errors.append(f"{name}: {type(exc).__name__}: {exc}")
    raise RuntimeError("Все поисковики недоступны или вернули пустой ответ. " + " | ".join(errors))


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
    queries = [f'"{handle}" profile'] + [f"site:{domain} {handle}" for domain in PLATFORMS.values()]
    return _search_many(queries, limit)


def search_telegram_public(query: str, limit: int = 12) -> list[dict[str, str]]:
    """Find relevant public Telegram pages; reject generic Telegram landing pages."""
    query = query.strip()
    if not query:
        raise ValueError("Укажи название канала, группы или ключевое слово.")

    tokens = [t.lower() for t in re.findall(r"[a-zа-яё0-9_]{3,}", query, flags=re.I)]
    if not tokens:
        raise ValueError("Добавь в запрос название или ключевое слово длиной от 3 символов.")

    # Avoid broad queries that mostly return Telegram's own official channels.
    queries = [
        f"site:t.me {query}",
        f"site:telegram.me {query}",
    ]
    found = _search_many(queries, limit * 3)
    telegram_hosts = {"t.me", "www.t.me", "telegram.me", "www.telegram.me"}
    excluded_paths = {"/telegram", "/desktop", "/proxy", "/socks", "/blog", "/faq"}
    relevant: list[dict[str, str]] = []

    for item in found:
        parsed = urlparse(item["url"])
        host = (parsed.hostname or "").lower()
        path = parsed.path.rstrip("/").lower()
        if host not in telegram_hosts or not path or path in excluded_paths:
            continue
        # Score actual channel title, slug and snippet against the user's terms.
        haystack = " ".join((item.get("title", ""), path.replace("/", " "), item.get("snippet", ""))).lower()
        matched = sum(1 for token in tokens if token in haystack)
        if matched == 0:
            continue
        item = dict(item)
        item["relevance"] = f"{matched}/{len(tokens)}"
        relevant.append(item)

    return _dedupe(relevant, limit)


def search_mentions(query: str, limit: int = 12) -> list[dict[str, str]]:
    query = query.strip()
    if not query:
        raise ValueError("Укажи фразу для поиска.")
    return search_public_web(f'"{query}"', limit)


def _search_many(queries: list[str], limit: int) -> list[dict[str, str]]:
    collected: list[dict[str, str]] = []
    errors: list[str] = []
    with ThreadPoolExecutor(max_workers=min(4, len(queries))) as pool:
        futures = [pool.submit(search_public_web, q, min(limit, 8)) for q in queries]
        for future in as_completed(futures):
            try:
                collected.extend(future.result())
            except Exception as exc:
                errors.append(str(exc))
    if not collected and errors:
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
