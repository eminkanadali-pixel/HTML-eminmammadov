# -*- coding: utf-8 -*-
"""
Butun layihenin yedek ZIP-ini yaradir.
TEHLUKESIZLIK: data/telegram.json icinde TOKEN SAXLANMIR (bos sablon yazilir).

    python tools/make_backup.py
"""
import json
import os
import shutil
import tempfile
import zipfile
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(os.path.dirname(ROOT), "YEDEKLER")
OUT = os.path.join(OUT_DIR, "Sexsi-Komekci-Yedek.zip")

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
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "update.log"))

        # tokeni cixar
        tg = os.path.join(stage, "data", "telegram.json")
        os.makedirs(os.path.dirname(tg), exist_ok=True)
        with open(tg, "w", encoding="utf-8") as f:
            json.dump(EMPTY_TG, f, ensure_ascii=False, indent=2)

        # zip
        os.makedirs(OUT_DIR, exist_ok=True)
        with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
            for base, dirs, files in os.walk(stage):
                for name in files:
                    full = os.path.join(base, name)
                    rel = os.path.relpath(full, stage)
                    z.write(full, os.path.join(os.path.basename(ROOT), rel))

        size = round(os.path.getsize(OUT) / 1024, 1)
        print("OK ->", OUT)
        print("  olcu      :", size, "KB")
        print("  tarix     :", datetime.now().strftime("%Y-%m-%d %H:%M"))
        print("  qeyd      : telegram.json icinde token YOXDUR (tehlukesiz)")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
