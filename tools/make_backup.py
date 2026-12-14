# -*- coding: utf-8 -*-
"""
Butun layihenin yedek ZIP-ini yaradir.
TEHLUKESIZLIK: data/telegram.json icinde TOKEN SAXLANMIR (bos sablon yazilir).

    python tools/make_backup.py
"""
import json
import os
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(os.path.dirname(ROOT), "YEDEKLER")
_TS = datetime.now().strftime("%Y%m%d-%H%M%S")
OUT = os.path.join(OUT_DIR, "Sexsi-Komekci-Yedek-%s.zip" % _TS)
LATEST = os.path.join(OUT_DIR, "Sexsi-Komekci-Yedek.zip")

SKIP_NAMES = {"update.log"}
EMPTY_TG = {
    "token": "",
    "chat_id": "",
    "_qeyd": "Yeni kompyuterde 3-TELEGRAM-QURASDIR.bat isledin",
}


def main():
    tmp = tempfile.mkdtemp(prefix="panel_backup_")
    stage = os.path.join(tmp, os.path.basename(ROOT))
    try:
        shutil.copytree(ROOT, stage,
                        ignore=shutil.ignore_patterns(
                            "__pycache__", "*.pyc", "update.log",
                            ".git", ".tools", "YEDEKLER",
                            "*.db-wal", "*.db-shm",
                            # agir / generasiya olunan qovluqlar (yedeye dusmesin)
                            ".venv", "venv", "node_modules", "dist",
                            ".ruff_cache", ".pytest_cache", ".vite",
                            "test-results", "playwright-report",
                            "*.tsbuildinfo", ".eslintcache"))

        # tokenləri çıxar
        tg = os.path.join(stage, "data", "telegram.json")
        os.makedirs(os.path.dirname(tg), exist_ok=True)
        with open(tg, "w", encoding="utf-8") as f:
            json.dump(EMPTY_TG, f, ensure_ascii=False, indent=2)

        st = os.path.join(stage, "data", "server_token.txt")
        if os.path.exists(st):
            with open(st, "w", encoding="utf-8") as f:
                f.write("")

        # SQLite-ı WAL ilə tutarlı şəkildə kopyala
        db_src = os.path.join(ROOT, "data", "panel.db")
        db_dst = os.path.join(stage, "data", "panel.db")
        if os.path.exists(db_src):
            src = sqlite3.connect(db_src)
            dst = sqlite3.connect(db_dst)
            try:
                with dst:
                    src.backup(dst)
            finally:
                src.close()
                dst.close()

        # zip
        os.makedirs(OUT_DIR, exist_ok=True)
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
            for base, dirs, files in os.walk(stage):
                for name in files:
                    full = os.path.join(base, name)
                    rel = os.path.relpath(full, stage)
                    z.write(full, os.path.join(os.path.basename(ROOT), rel))

        size = round(os.path.getsize(OUT) / 1024, 1)
        shutil.copyfile(OUT, LATEST)
        print("OK ->", OUT)
        print("  son yedek :", LATEST)
        print("  olcu      :", size, "KB")
        print("  tarix     :", datetime.now().strftime("%Y-%m-%d %H:%M"))
        print("  qeyd      : telegram.json ve server_token.txt icinde token YOXDUR")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
