"""Tavily web search tool with full page content fetching."""

from __future__ import annotations

import logging
import os
from typing import Annotated, Literal

import httpx
from langchain.tools import InjectedToolArg, tool
from markdownify import markdownify
from tavily import TavilyClient

from deep_researcher.config.settings import Settings, get_settings
from deep_researcher.tools.url_safety import validate_url_for_fetch

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 10.0
USER_AGENT = "Mozilla/5.0 (compatible; DeepResearcher/0.1; +https://github.com/deep-researcher)"


def truncate_content(content: str, max_chars: int) -> str:
    if len(content) <= max_chars:
        return content
    return content[:max_chars] + "\n\n[Content truncated due to size limit]"


def _request_hook(request: httpx.Request) -> None:
    validate_url_for_fetch(str(request.url))


def fetch_webpage_content(
    url: str,
    timeout: float = DEFAULT_TIMEOUT,
    settings: Settings | None = None,
) -> str:
    """Fetch webpage and convert HTML to markdown."""
    settings = settings or get_settings()
    headers = {"User-Agent": USER_AGENT}
    try:
        validate_url_for_fetch(url)
        with httpx.Client(
            headers=headers,
            timeout=timeout,
            follow_redirects=True,
            event_hooks={"request": [_request_hook]},
        ) as client:
            response = client.get(url)
            response.raise_for_status()
            raw = response.content[: settings.max_fetch_response_bytes]
            text = raw.decode("utf-8", errors="replace")
            markdown = markdownify(text)
            return truncate_content(markdown, settings.max_page_content_chars)
    except Exception as exc:
        logger.warning("Failed to fetch %s: %s", url, exc)
        return f"Error fetching {url}: {exc!s}"


def _get_tavily_client() -> TavilyClient:
    api_key = os.environ.get("TAVILY_API_KEY", "")
    if not api_key:
        msg = "TAVILY_API_KEY environment variable is not set"
        raise ValueError(msg)
    return TavilyClient(api_key=api_key)


@tool(parse_docstring=True)
def tavily_search(
    query: str,
    max_results: Annotated[int, InjectedToolArg] = 3,
    topic: Annotated[
        Literal["general", "news", "finance"],
        InjectedToolArg,
    ] = "general",
) -> str:
    """Search the web for information on a given query.

    Uses Tavily to discover relevant URLs, then fetches and returns
    full webpage content as markdown.

    Args:
        query: Search query to execute
        max_results: Maximum number of results to return (default: 3)
        topic: Topic filter - 'general', 'news', or 'finance' (default: 'general')

    Returns:
        Formatted search results with full webpage content
    """
    client = _get_tavily_client()
    search_results = client.search(
        query,
        max_results=max_results,
        topic=topic,
    )
    result_texts: list[str] = []
    for result in search_results.get("results", []):
        url = result["url"]
        title = result["title"]
        content = fetch_webpage_content(url)
        result_texts.append(f"## {title}\n**URL:** {url}\n\n{content}\n---")

    if not result_texts:
        return f"No results found for '{query}'."

    return f"Found {len(result_texts)} result(s) for '{query}':\n\n" + "\n".join(result_texts)
