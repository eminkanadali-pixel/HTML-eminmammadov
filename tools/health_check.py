# -*- coding: utf-8 -*-
"""Layihə sağlamlıq yoxlaması: DB bütövlüyü, fayllar, mənbə registri.

    python tools/health_check.py
    python tools/health_check.py --json
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys

from common import ROOT
from source_registry import load_registry

REQUIRED_FILES = (
    "tools/sources.py",
    "data/config.example.json",
)


def _db_check(path: str) -> dict:
    if not os.path.exists(path):
        return {"ok": False, "exists": False, "error": "fayl yoxdur"}
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            tables = [
                row[0]
                for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            ]
            items = 0
            if "items" in tables:
                items = int(conn.execute("SELECT COUNT(*) FROM items").fetchone()[0])
            return {
                "ok": integrity == "ok",
                "exists": True,
                "integrity": integrity,
                "items": items,
                "tables": len(tables),
            }
        finally:
            conn.close()
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "exists": True, "error": str(exc)[:160]}


def run_checks(root: str | None = None) -> dict:
    root = root or ROOT
    missing = [rel for rel in REQUIRED_FILES if not os.path.exists(os.path.join(root, rel))]
    registry = load_registry(os.path.join(root, "data", "sources.json"))
    enabled = [spec for spec in registry if spec.get("enabled", True)]
    checks = {
        "root": root,
        "missing_files": missing,
        "panel_db": _db_check(os.path.join(root, "data", "panel.db")),
        "app_db": _db_check(os.path.join(root, "panel-app", "data", "app.db")),
        "registry": {
            "ok": len(enabled) > 0,
            "total": len(registry),
            "enabled": len(enabled),
        },
    }
    checks["ok"] = (
        not missing
        and checks["panel_db"]["ok"]
        and checks["app_db"]["ok"]
        and checks["registry"]["ok"]
    )
    return checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Layihə sağlamlıq yoxlaması")
    parser.add_argument("--root", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    result = run_checks(args.root or ROOT)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        pd = result["panel_db"]
        ad = result["app_db"]
        reg = result["registry"]
        print(f"panel.db : {'OK' if pd['ok'] else 'XƏTA'} ({pd.get('items', 0)} elan)")
        print(f"app.db   : {'OK' if ad['ok'] else 'XƏTA'}")
        print(f"registry : {reg['enabled']}/{reg['total']} aktiv mənbə")
        if result["missing_files"]:
            print("çatışmayan:", ", ".join(result["missing_files"]))
        print("Nəticə  :", "OK" if result["ok"] else "XƏTA")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
