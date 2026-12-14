"""SQLite migrations — versiyalı sxem dəyişiklikləri.

Hər migration bir dəfə tətbiq olunur və `schema_migrations` cədvəlində qeyd edilir.
Yeni cədvəl/sütun əlavə edəndə `MIGRATIONS` siyahısına yeni `Migration` əlavə edin.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    sql: str


MIGRATIONS: tuple[Migration, ...] = (
    Migration(
        1,
        "core_state_tables",
        """
        CREATE TABLE IF NOT EXISTS state (
            uid TEXT NOT NULL,
            field TEXT NOT NULL,
            value TEXT,
            item_json TEXT,
            ts TEXT,
            PRIMARY KEY (uid, field)
        );
        CREATE TABLE IF NOT EXISTS state_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL,
            field TEXT NOT NULL,
            value TEXT,
            item_json TEXT,
            ts TEXT
        );
        CREATE TABLE IF NOT EXISTS ai_cache (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            ts TEXT
        );
        """,
    ),
    Migration(
        2,
        "state_indexes",
        """
        CREATE INDEX IF NOT EXISTS idx_state_field_value ON state(field, value);
        CREATE INDEX IF NOT EXISTS idx_state_history_field_id ON state_history(field, id);
        """,
    ),
    Migration(
        3,
        "saved_searches",
        """
        CREATE TABLE IF NOT EXISTS saved_searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            params_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """,
    ),
)


def apply_migrations(conn: sqlite3.Connection) -> list[int]:
    """Gözləyən migration-ları sıra ilə tətbiq edir, tətbiq olunan versiyaları qaytarır."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        "version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL)"
    )
    existing = {int(row[0]) for row in conn.execute("SELECT version FROM schema_migrations")}
    applied: list[int] = []
    for migration in sorted(MIGRATIONS, key=lambda item: item.version):
        if migration.version in existing:
            continue
        conn.executescript(migration.sql)
        conn.execute(
            "INSERT OR REPLACE INTO schema_migrations (version, name, applied_at) "
            "VALUES (?, ?, datetime('now'))",
            (migration.version, migration.name),
        )
        conn.commit()
        applied.append(migration.version)
    return applied


def current_version(conn: sqlite3.Connection) -> int:
    try:
        row = conn.execute("SELECT COALESCE(MAX(version), 0) FROM schema_migrations").fetchone()
    except sqlite3.Error:
        return 0
    return int(row[0]) if row else 0
