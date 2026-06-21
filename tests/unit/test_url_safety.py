"""Unit tests for URL safety checks."""

import pytest

from deep_researcher.tools.url_safety import validate_url_for_fetch


def test_validate_url_allows_public_https() -> None:
    validate_url_for_fetch("https://example.com/path")


def test_validate_url_blocks_localhost() -> None:
    with pytest.raises(ValueError, match="Blocked"):
        validate_url_for_fetch("http://localhost/admin")


def test_validate_url_blocks_private_ip() -> None:
    with pytest.raises(ValueError, match="Blocked"):
        validate_url_for_fetch("http://127.0.0.1/")


def test_validate_url_blocks_metadata_host() -> None:
    with pytest.raises(ValueError, match="Blocked hostname"):
        validate_url_for_fetch("http://metadata.google.internal/computeMetadata/v1/")


def test_validate_url_blocks_non_http_scheme() -> None:
    with pytest.raises(ValueError, match="Unsupported URL scheme"):
        validate_url_for_fetch("file:///etc/passwd")
