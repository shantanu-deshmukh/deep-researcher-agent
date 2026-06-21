"""Unit tests for SQLite checkpointer."""

from pathlib import Path

from deep_researcher.agent.checkpointer import get_checkpointer


def test_get_checkpointer_creates_db(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    checkpointer = get_checkpointer(data_dir)
    assert checkpointer is not None
    assert (data_dir / "checkpoints.db").exists()


def test_get_checkpointer_is_thread_local(tmp_path: Path) -> None:
    import threading

    data_dir = tmp_path / "data"
    results: list[object] = []

    def worker() -> None:
        results.append(get_checkpointer(data_dir))

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()

    main_checkpointer = get_checkpointer(data_dir)
    assert len(results) == 1
    assert results[0] is not main_checkpointer
