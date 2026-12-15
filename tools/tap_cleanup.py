# -*- coding: utf-8 -*-
"""Tap.az mənbəli elanların təhlükəsiz gizlədilməsi.

Əvvəlcə panel.db-nin ehtiyat nüsxəsi götürülür. Ulduzlu, qeydli, müraciət
statusu olan və ya xatırlatması olan Tap.az elanları saxlanılır və
`archive_source='Tap.az'` ilə işarələnir. Qalanlar silinmir — `hidden=1`
edilir (geri qaytarıla bilər).
"""
from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import sys
from datetime import datetime

ROOT = os.environ.get("PANEL_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from db import DB  # noqa: E402


def _protected_uids(app_db: str) -> set[str]:
    protected: set[str] = set()
    if not os.path.exists(app_db):
        return protected
    conn = sqlite3.connect(app_db)
    try:
        try:
            for row in conn.execute("SELECT uid FROM state WHERE field='star' AND value='1'"):
                protected.add(str(row[0]))
            for row in conn.execute(
                "SELECT uid FROM state WHERE field='status' AND COALESCE(value,'') <> ''"
            ):
                protected.add(str(row[0]))
        except sqlite3.OperationalError:
            pass
        try:
            for row in conn.execute("SELECT DISTINCT uid FROM notes WHERE COALESCE(uid,'') <> ''"):
                protected.add(str(row[0]))
        except sqlite3.OperationalError:
            pass
        try:
            for row in conn.execute(
                "SELECT DISTINCT uid FROM reminders WHERE COALESCE(uid,'') <> ''"
            ):
                protected.add(str(row[0]))
        except sqlite3.OperationalError:
            pass
    finally:
        conn.close()
    return protected


def cleanup_tap(
    panel_db: str | None = None,
    app_db: str | None = None,
    backup: bool = True,
) -> dict:
    panel_db = panel_db or os.path.join(ROOT, "data", "panel.db")
    app_db = app_db or os.path.join(ROOT, "panel-app", "data", "app.db")
    result = {
        "tap_total": 0,
        "protected": 0,
        "hidden": 0,
        "already_hidden": 0,
        "backup": "",
    }
    if not os.path.exists(panel_db):
        return result
    if backup:
        backups = os.path.join(os.path.dirname(panel_db), "backups")
        os.makedirs(backups, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = os.path.join(backups, f"panel_before_tap_cleanup_{stamp}.db")
        shutil.copy2(panel_db, target)
        result["backup"] = target
    db = DB(panel_db).init()
    conn = db.conn
    protected = _protected_uids(app_db)
    rows = conn.execute(
        "SELECT uid FROM items WHERE source='Tap.az' OR source LIKE 'Tap.az%'"
    ).fetchall()
    result["tap_total"] = len(rows)
    for row in rows:
        uid = str(row["uid"])
        if uid in protected:
            result["protected"] += 1
            conn.execute(
                "UPDATE items SET archive_source='Tap.az', hidden=0 WHERE uid=?", (uid,)
            )
        else:
            current = conn.execute(
                "SELECT hidden FROM items WHERE uid=?", (uid,)
            ).fetchone()
            if current and int(current["hidden"] or 0) == 1:
                result["already_hidden"] += 1
            else:
                result["hidden"] += 1
            conn.execute(
                "UPDATE items SET archive_source='Tap.az', hidden=1 WHERE uid=?", (uid,)
            )
    conn.commit()
    db.close()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tap.az elanlarını gizlət (yedəklə)")
    parser.add_argument("--panel-db", default="")
    parser.add_argument("--app-db", default="")
    parser.add_argument("--no-backup", action="store_true")
    args = parser.parse_args(argv)
    data = cleanup_tap(
        args.panel_db or None,
        args.app_db or None,
        backup=not args.no_backup,
    )
    print(
        f"Tap.az: cəmi {data['tap_total']}, qorunan {data['protected']}, "
        f"gizlədilən {data['hidden']}, artıq gizli {data['already_hidden']}"
    )
    if data["backup"]:
        print("Yedək:", data["backup"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
