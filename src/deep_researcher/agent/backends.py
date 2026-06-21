"""Virtual filesystem backend configuration."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from deepagents.backends import CompositeBackend, StateBackend, StoreBackend
from langgraph.store.sqlite import SqliteStore

_stores: dict[str, SqliteStore] = {}
_store_lock = threading.Lock()


def get_store(data_dir: Path) -> SqliteStore:
    """Return a shared SQLite-backed store for durable report persistence."""
    key = str(data_dir.resolve())
    with _store_lock:
        if key not in _stores:
            data_dir.mkdir(parents=True, exist_ok=True)
            db_path = data_dir / "store.db"
            conn = sqlite3.connect(
                str(db_path),
                check_same_thread=False,
                isolation_level=None,
            )
            conn.execute("PRAGMA journal_mode=WAL")
            store = SqliteStore(conn)
            store.setup()
            _stores[key] = store
        return _stores[key]


def create_backend(data_dir: Path) -> CompositeBackend:
    """Create a composite backend: ephemeral scratch + durable reports."""
    store = get_store(data_dir)

    return CompositeBackend(
        default=StateBackend(),
        routes={
            "/reports/": StoreBackend(store=store),
            "/final_report.md": StoreBackend(store=store),
            "/research_request.md": StoreBackend(store=store),
        },
    )
