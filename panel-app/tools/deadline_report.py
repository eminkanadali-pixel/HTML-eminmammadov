# -*- coding: utf-8 -*-
"""Tarix məlumatının təzəliyi hesabatı.

İstifadə (panel-app qovluğundan):
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\deadline_report.py
    backend\\.venv\\Scripts\\python.exe -X utf8 tools\\deadline_report.py --days 60
"""

import argparse
import sys
from pathlib import Path

PANEL_APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PANEL_APP / "backend"))

from app import repository as repo  # noqa: E402


def _fmt(row):
    checked = row.get("deadline_checked") or "—"
    age = row.get("days_since_check")
    age_text = f"{age} gün" if age is not None else "naməlum"
    return f"  - {row['id']:<26} deadline={row.get('deadline') or '—':<12} yoxlanıb={checked} ({age_text})"


def main():
    parser = argparse.ArgumentParser(description="Opportunity deadline freshness report")
    parser.add_argument("--days", type=int, default=30, help="maksimum yoxlama yaşı (gün)")
    args = parser.parse_args()

    rep = repo.deadline_report(args.days)
    print(f"Katalog: {rep['total']} aktiv kart | maks. yoxlama yaşı: {rep['max_age_days']} gün")
    print(f"\nYenilənmə lazımdır ({len(rep['stale'])}):")
    for row in rep["stale"]:
        print(_fmt(row))
    print(f"\nVaxtı keçmiş ({len(rep['expired'])}):")
    for row in rep["expired"]:
        print(_fmt(row))
    print(f"\nDəqiq ISO tarix yoxdur ({len(rep['missing_iso'])}):")
    for row in rep["missing_iso"]:
        print(_fmt(row))


if __name__ == "__main__":
    main()
