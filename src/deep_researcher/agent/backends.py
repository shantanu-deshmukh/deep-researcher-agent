"""Virtual filesystem backend configuration."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path
from typing import Any

from deepagents.backends import CompositeBackend, StateBackend, StoreBackend
from langgraph.config import get_config
from langgraph.store.sqlite import SqliteStore

RUN_ID_KEY = "research_run_id"

_FINAL_REPORT = "final_report"
_RESEARCH_REQUEST = "research_request"
# CompositeBackend strips the matched route, so a single-file route is stored under "/".
_ROUTE_ROOT_KEY = "/"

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


def _run_namespace(run_id: str, name: str) -> tuple[str, ...]:
    return ("runs", run_id, name)


def _run_file_backend(store: SqliteStore, name: str) -> StoreBackend:
    """Store one file per run, so runs never see or block each other's files."""

    def namespace(_runtime: Any) -> tuple[str, ...]:
        return _run_namespace(get_config()["configurable"][RUN_ID_KEY], name)

    return StoreBackend(store=store, namespace=namespace)


def read_final_report(data_dir: Path, run_id: str) -> str | None:
    """Return the report written during a run, or None if it did not write one."""
    item = get_store(data_dir).get(_run_namespace(run_id, _FINAL_REPORT), _ROUTE_ROOT_KEY)
    return str(item.value["content"]) if item else None


def create_backend(data_dir: Path) -> CompositeBackend:
    """Create a composite backend: ephemeral scratch + durable reports."""
    store = get_store(data_dir)

    return CompositeBackend(
        default=StateBackend(),
        routes={
            "/reports/": StoreBackend(store=store, namespace=lambda _runtime: ("filesystem",)),
            "/final_report.md/": _run_file_backend(store, _FINAL_REPORT),
            "/research_request.md/": _run_file_backend(store, _RESEARCH_REQUEST),
        },
    )
