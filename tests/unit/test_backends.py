"""Unit tests for backend store configuration."""

from pathlib import Path

from deep_researcher.agent.backends import create_backend, get_store, read_final_report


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


def test_read_final_report_is_scoped_to_run(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    get_store(data_dir).put(("runs", "run-1", "final_report"), "/", {"content": "# Report"})
    assert read_final_report(data_dir, "run-1") == "# Report"
    assert read_final_report(data_dir, "run-2") is None
