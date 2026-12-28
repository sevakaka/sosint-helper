from __future__ import annotations

from urllib.parse import quote_plus
import aiohttp
from bs4 import BeautifulSoup


async def search_public_web(query: str, limit: int = 5) -> list[dict[str, str]]:
    """Search DuckDuckGo's public HTML results; no login or private data access."""
    url = "https://html.duckduckgo.com/html/?q=" + quote_plus(query)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; SosintHelper/1.0)"}
    timeout = aiohttp.ClientTimeout(total=15)
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        async with session.get(url) as response:
            response.raise_for_status()
            html = await response.text()

    soup = BeautifulSoup(html, "html.parser")
    results: list[dict[str, str]] = []
    for item in soup.select(".result"):
        link = item.select_one(".result__a")
        snippet = item.select_one(".result__snippet")
        if not link:
            continue
        href = link.get("href", "")
        title = link.get_text(" ", strip=True)
        description = snippet.get_text(" ", strip=True) if snippet else ""
        if href and title:
            results.append({"title": title, "url": href, "snippet": description})
        if len(results) >= max(1, min(limit, 10)):
            break
    return results
