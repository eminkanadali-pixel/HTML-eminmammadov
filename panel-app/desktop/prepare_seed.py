"""Standalone exe üçün paketlənəcək resursları hazırlayır: `desktop/seed/`.

Paketə daxil olur:
  seed/frontend_dist   — Vite build (frontend)
  seed/tools           — yeniləmə/bildiriş skriptləri + panel_template.html
  seed/data            — learning/places kataloqları, config nümunəsi, təmizlənmiş panel.db
  seed/panel-app/data  — opportunities kataloqu
Şəxsi fayllar (auth.json, app.db, session_secret, telegram.json) paketə düşmür.
"""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent
ROOT = PANEL.parent
SEED = HERE / "seed"


def _copy_tree(src: Path, dst: Path, patterns: tuple[str, ...] | None = None) -> int:
    if not src.exists():
        return 0
    count = 0
    for path in sorted(src.rglob("*")):
        if not path.is_file():
            continue
        if patterns and not any(path.match(pattern) for pattern in patterns):
            continue
        if "__pycache__" in path.parts:
            continue
        target = dst / path.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        count += 1
    return count


def _snapshot_db(src: Path, dst: Path) -> bool:
    if not src.exists():
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    source = sqlite3.connect(src)
    target = sqlite3.connect(dst)
    try:
        with target:
            source.backup(target)
        # Köhnə panelin şəxsi state cədvəlini seed-ə salmırıq
        target.execute("DROP TABLE IF EXISTS state")
        target.execute("DROP TABLE IF EXISTS runs")
        target.commit()
        target.execute("VACUUM")
        target.commit()
    finally:
        source.close()
        target.close()
    return True


def build_seed() -> dict[str, int]:
    if SEED.exists():
        shutil.rmtree(SEED)
    counts: dict[str, int] = {}
    counts["frontend"] = _copy_tree(PANEL / "frontend" / "dist", SEED / "frontend_dist")
    counts["tools"] = _copy_tree(ROOT / "tools", SEED / "tools", ("*.py", "*.html"))
    data_dir = SEED / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    data_count = 0
    for name in ("learning.json", "places.json", "config.example.json"):
        src = ROOT / "data" / name
        if src.exists():
            shutil.copy2(src, data_dir / name)
            data_count += 1
    if _snapshot_db(ROOT / "data" / "panel.db", data_dir / "panel.db"):
        data_count += 1
    counts["data"] = data_count
    counts["opportunities"] = _copy_tree(
        PANEL / "data" / "opportunities", SEED / "panel-app" / "data" / "opportunities"
    )
    return counts


if __name__ == "__main__":
    result = build_seed()
    print("Seed hazırdır:", SEED)
    for key, value in result.items():
        print(f"  {key:14s} {value} fayl")
