"""Search public web pages. This module never accesses private accounts or data."""
from __future__ import annotations

from html.parser import HTMLParser
from urllib.parse import quote_plus, urlparse, parse_qs
from urllib.request import Request, urlopen


class _ResultParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.results: list[dict[str, str]] = []
        self._in_result = False
        self._capture: str | None = None
        self._title: list[str] = []
        self._snippet: list[str] = []
        self._url = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = (attrs_dict.get("class") or "").split()
        if "result" in classes:
            self._in_result = True
            self._title, self._snippet, self._url = [], [], ""
        if not self._in_result:
            return
        if tag == "a" and "result__a" in classes:
            self._capture = "title"
            self._url = attrs_dict.get("href") or ""
        elif "result__snippet" in classes:
            self._capture = "snippet"

    def handle_data(self, data: str) -> None:
        if self._capture == "title":
            self._title.append(data)
        elif self._capture == "snippet":
            self._snippet.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._capture == "title":
            self._capture = None
        if tag in ("div", "article") and self._in_result:
            title = " ".join("".join(self._title).split())
            snippet = " ".join("".join(self._snippet).split())
            url = self._clean_url(self._url)
            if title and url:
                self.results.append({"title": title, "url": url, "snippet": snippet})
            self._in_result = False
            self._capture = None

    @staticmethod
    def _clean_url(value: str) -> str:
        if value.startswith("//"):
            value = "https:" + value
        parsed = urlparse(value)
        if "duckduckgo.com" in parsed.netloc and parsed.path.startswith("/l/"):
            value = parse_qs(parsed.query).get("uddg", [value])[0]
        return value if urlparse(value).scheme in ("http", "https") else ""


def search_public_web(query: str, limit: int = 8) -> list[dict[str, str]]:
    """Return a small list of public search results from DuckDuckGo HTML."""
    query = query.strip()
    if not query:
        raise ValueError("Введите поисковый запрос.")
    limit = max(1, min(int(limit), 10))
    url = "https://html.duckduckgo.com/html/?q=" + quote_plus(query)
    request = Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Safari/537.36"},
    )
    with urlopen(request, timeout=20) as response:
        html = response.read().decode("utf-8", errors="replace")
    parser = _ResultParser()
    parser.feed(html)
    return parser.results[:limit]
