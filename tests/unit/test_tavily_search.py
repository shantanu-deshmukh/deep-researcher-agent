"""Unit tests for Tavily search tool."""

from unittest.mock import MagicMock, patch

from deep_researcher.config.settings import Settings
from deep_researcher.tools.tavily_search import (
    fetch_webpage_content,
    tavily_search,
    truncate_content,
)


def test_fetch_webpage_content_handles_error() -> None:
    with patch("deep_researcher.tools.tavily_search.httpx.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.get.side_effect = Exception("connection failed")
        mock_client_cls.return_value = mock_client

        result = fetch_webpage_content("https://example.com")
        assert "Error fetching" in result


def test_truncate_content() -> None:
    assert truncate_content("abc", 10) == "abc"
    truncated = truncate_content("abcdefghij", 5)
    assert truncated.startswith("abcde")
    assert "truncated" in truncated


@patch.dict("os.environ", {"TAVILY_API_KEY": "test-key"})
@patch("deep_researcher.tools.tavily_search.fetch_webpage_content")
@patch("deep_researcher.tools.tavily_search._get_tavily_client")
def test_tavily_search_returns_formatted_results(
    mock_client_fn: MagicMock,
    mock_fetch: MagicMock,
) -> None:
    mock_client = MagicMock()
    mock_client_fn.return_value = mock_client
    mock_client.search.return_value = {
        "results": [
            {"url": "https://example.com", "title": "Example"},
        ]
    }
    mock_fetch.return_value = "Page content here"

    result = tavily_search.invoke({"query": "test query"})
    assert "Example" in result
    assert "Page content here" in result
    assert "Found 1 result" in result


@patch.dict("os.environ", {"TAVILY_API_KEY": "test-key"})
@patch("deep_researcher.tools.tavily_search._get_tavily_client")
def test_tavily_search_no_results(mock_client_fn: MagicMock) -> None:
    mock_client = MagicMock()
    mock_client_fn.return_value = mock_client
    mock_client.search.return_value = {"results": []}

    result = tavily_search.invoke({"query": "obscure query xyz"})
    assert "No results found" in result


@patch("deep_researcher.tools.tavily_search.validate_url_for_fetch")
@patch("deep_researcher.tools.tavily_search.markdownify")
def test_fetch_webpage_content_truncates_large_pages(
    mock_markdownify: MagicMock,
    mock_validate: MagicMock,
) -> None:
    mock_markdownify.return_value = "x" * 100
    mock_response = MagicMock()
    mock_response.content = b"<html></html>"
    mock_response.raise_for_status.return_value = None

    with patch("deep_researcher.tools.tavily_search.httpx.Client") as mock_client_cls:
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.get.return_value = mock_response
        mock_client_cls.return_value = mock_client

        settings = Settings(DEEP_RESEARCHER_MAX_PAGE_CONTENT_CHARS=20)
        result = fetch_webpage_content("https://example.com", settings=settings)
        assert len(result) <= 20 + len("\n\n[Content truncated due to size limit]")
        assert "truncated" in result
