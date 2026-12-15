"""Sistem məlumatı və yedəkləmə servisi."""

from __future__ import annotations

import os
import platform
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from .. import backup
from ..config import settings
from ..db import current_version, state_connection
from ..db.connection import items_db_path, state_db_path
from ..paths import ROOT


def backup_dir() -> Path:
    override = os.environ.get("PANEL_BACKUP_DIR", "").strip()
    return Path(override) if override else backup.DEFAULT_OUT


def backup_files() -> list[dict[str, Any]]:
    directory = backup_dir()
    if not directory.exists():
        return []
    files: list[dict[str, Any]] = []
    for path in sorted(
        directory.glob("panel-app-backup-*.zip"), key=lambda p: p.stat().st_mtime, reverse=True
    )[:20]:
        stat = path.stat()
        files.append(
            {
                "name": path.name,
                "size_kb": round(stat.st_size / 1024, 1),
                "created_at": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
            }
        )
    return files


def create_system_backup() -> dict[str, Any]:
    path = backup.create_backup(out_dir=backup_dir())
    return {
        "name": path.name,
        "path": str(path),
        "size_kb": round(path.stat().st_size / 1024, 1),
    }


def system_info() -> dict[str, Any]:
    with state_connection() as conn:
        migration = current_version(conn)
    return {
        "app": settings.app_name,
        "version": settings.version,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "root": str(ROOT),
        "state_db": str(state_db_path()),
        "items_db": str(items_db_path()),
        "items_db_exists": items_db_path().exists(),
        "migration_version": migration,
        "backup_dir": str(backup_dir()),
        "backups": backup_files(),
    }
