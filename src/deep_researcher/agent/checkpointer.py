"""SQLite checkpointer for thread persistence."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

_thread_local = threading.local()


def get_checkpointer(data_dir: Path) -> SqliteSaver:
    """Return a thread-local SQLite checkpointer for safe concurrent access."""
    data_key = str(data_dir.resolve())
    checkpointers: dict[str, SqliteSaver] | None = getattr(
        _thread_local,
        "checkpointers",
        None,
    )
    if checkpointers is None:
        checkpointers = {}
        _thread_local.checkpointers = checkpointers

    if data_key not in checkpointers:
        data_dir.mkdir(parents=True, exist_ok=True)
        db_path = data_dir / "checkpoints.db"
        conn = sqlite3.connect(str(db_path), check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL")
        checkpointers[data_key] = SqliteSaver(conn)

    return checkpointers[data_key]
