"""SQLite bağlantıları: oxunan panel bazası (panel.db) və tətbiq state bazası (app.db)."""

from __future__ import annotations

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from ..paths import APP_DATA, DATA_ROOT
from .migrations import apply_migrations

ITEMS_DB = DATA_ROOT / "data" / "panel.db"
LIVE_PATH = DATA_ROOT / "data" / "live.json"


def items_db_path() -> Path:
    return ITEMS_DB


def state_db_path() -> Path:
    """Tətbiq state DB yolu; testlər `PANEL_APP_DB` ilə izolə edilir."""
    override = os.environ.get("PANEL_APP_DB", "").strip()
    return Path(override) if override else APP_DATA / "app.db"


def connect_items() -> sqlite3.Connection | None:
    """panel.db yalnız oxunaq rejimdə açılır (yoxdursa None)."""
    path = items_db_path()
    if not path.exists():
        return None
    uri = f"file:{path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def items_connection() -> Iterator[sqlite3.Connection | None]:
    conn = connect_items()
    try:
        yield conn
    finally:
        if conn is not None:
            conn.close()


def connect_state() -> sqlite3.Connection:
    path = state_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000")
    apply_migrations(conn)
    return conn


@contextmanager
def state_connection() -> Iterator[sqlite3.Connection]:
    conn = connect_state()
    try:
        yield conn
    finally:
        conn.close()
