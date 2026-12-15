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
    Migration(
        4,
        "profile_and_notes",
        """
        CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            full_name TEXT NOT NULL DEFAULT '',
            headline TEXT NOT NULL DEFAULT '',
            skills TEXT NOT NULL DEFAULT '',
            experience_years INTEGER NOT NULL DEFAULT 0,
            languages TEXT NOT NULL DEFAULT '',
            remote_pref TEXT NOT NULL DEFAULT '',
            location TEXT NOT NULL DEFAULT '',
            min_salary INTEGER NOT NULL DEFAULT 0,
            updated_at TEXT NOT NULL DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL,
            body TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'note',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_notes_uid ON notes(uid);
        """,
    ),
    Migration(
        5,
        "reminders",
        """
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            uid TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL,
            due_at TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders(due_at);
        """,
    ),
    Migration(
        6,
        "rates_and_source_runs",
        """
        CREATE TABLE IF NOT EXISTS rates (
            date TEXT NOT NULL,
            code TEXT NOT NULL,
            name TEXT NOT NULL DEFAULT '',
            nominal INTEGER NOT NULL DEFAULT 1,
            value REAL NOT NULL,
            updated_at TEXT NOT NULL,
            PRIMARY KEY (date, code)
        );
        CREATE TABLE IF NOT EXISTS source_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT NOT NULL,
            started TEXT NOT NULL,
            finished TEXT NOT NULL,
            ok INTEGER NOT NULL DEFAULT 0,
            items_found INTEGER NOT NULL DEFAULT 0,
            items_new INTEGER NOT NULL DEFAULT 0,
            http_status INTEGER,
            error TEXT NOT NULL DEFAULT '',
            duration_ms INTEGER NOT NULL DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_source_runs_source ON source_runs(source, id DESC);
        """,
    ),
    Migration(
        7,
        "deadline_alerts",
        """
        CREATE TABLE IF NOT EXISTS deadline_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key TEXT NOT NULL UNIQUE,
            source_kind TEXT NOT NULL,
            uid TEXT NOT NULL,
            title TEXT NOT NULL,
            org TEXT NOT NULL DEFAULT '',
            deadline TEXT NOT NULL,
            days_left INTEGER NOT NULL,
            milestone INTEGER NOT NULL,
            url TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            dismissed INTEGER NOT NULL DEFAULT 0,
            dismissed_at TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_deadline_alerts_dismissed
            ON deadline_alerts(dismissed, days_left);
        """,
    ),
    Migration(
        8,
        "item_snapshots",
        """
        CREATE TABLE IF NOT EXISTS item_snapshots (
            uid TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT '',
            company TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL DEFAULT '',
            url TEXT NOT NULL DEFAULT '',
            deadline TEXT NOT NULL DEFAULT '',
            content_text TEXT NOT NULL DEFAULT '',
            content_source TEXT NOT NULL DEFAULT '',
            snapshot_json TEXT NOT NULL,
            fetched_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_item_snapshots_updated
            ON item_snapshots(updated_at DESC);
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
