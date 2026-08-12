"""Web search via Tavily. Returns normalized results with raw content."""
from __future__ import annotations

from functools import lru_cache
from typing import List, TypedDict
from urllib.parse import urlparse

from tavily import TavilyClient

from ..config import get_settings


class SearchResult(TypedDict):
    title: str
    url: str
    domain: str
    content: str  # snippet
    raw_content: str  # full page text when available
    score: float  # Tavily relevance score


@lru_cache
def _client() -> TavilyClient:
    return TavilyClient(api_key=get_settings().tavily_api_key)


def _domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().removeprefix("www.")
    except Exception:
        return ""


def search(query: str, max_results: int | None = None) -> List[SearchResult]:
    settings = get_settings()
    resp = _client().search(
        query=query,
        max_results=max_results or settings.search_results_per_query,
        include_raw_content=True,
        search_depth="advanced",
    )
    results: List[SearchResult] = []
    for item in resp.get("results", []):
        url = item.get("url", "")
        results.append(
            SearchResult(
                title=item.get("title", ""),
                url=url,
                domain=_domain(url),
                content=item.get("content", "") or "",
                raw_content=(item.get("raw_content") or item.get("content") or "")[:8000],
                score=float(item.get("score", 0.0) or 0.0),
            )
        )
    return results
