"""Unit tests for backend store configuration."""

from pathlib import Path

from deep_researcher.agent.backends import create_backend, get_store


def test_get_store_is_shared(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    store_a = get_store(data_dir)
    store_b = get_store(data_dir)
    assert store_a is store_b


def test_create_backend_uses_sqlite_store(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    backend = create_backend(data_dir)
    assert backend is not None
    assert (data_dir / "store.db").exists()
