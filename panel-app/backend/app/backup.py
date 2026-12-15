"""Panel-app backup: consistent SQLite copy + opportunity JSON, no secrets."""

import json
import os
import sqlite3
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from .paths import APP_DATA, DATA_ROOT, ROOT

DEFAULT_OUT = (DATA_ROOT / "backups") if os.environ.get("PANEL_HOME") else ROOT.parent / "YEDEKLER"


def create_backup(out_dir=None, data_dir=None):
    data_dir = Path(data_dir or APP_DATA)
    out_dir = Path(out_dir or DEFAULT_OUT)
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    zip_path = out_dir / f"panel-app-backup-{ts}.zip"
    manifest: dict[str, Any] = {
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": str(data_dir),
        "files": [],
    }
    with tempfile.TemporaryDirectory() as td:
        stage = Path(td) / "panel-app-data"
        stage.mkdir(parents=True)
        db_src = data_dir / "app.db"
        if db_src.exists():
            src = sqlite3.connect(db_src)
            dst = sqlite3.connect(stage / "app.db")
            try:
                with dst:
                    src.backup(dst)
            finally:
                src.close()
                dst.close()
            manifest["files"].append("app.db")
        items_db = data_dir.parent.parent / "data" / "panel.db"
        if items_db.exists():
            src = sqlite3.connect(items_db)
            dst = sqlite3.connect(stage / "panel.db")
            try:
                with dst:
                    src.backup(dst)
            finally:
                src.close()
                dst.close()
            manifest["files"].append("panel.db")
        opp = data_dir / "opportunities"
        if opp.exists():
            (stage / "opportunities").mkdir()
            for path in sorted(opp.glob("*.json")):
                (stage / "opportunities" / path.name).write_bytes(path.read_bytes())
                manifest["files"].append(f"opportunities/{path.name}")
        (stage / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for path in stage.rglob("*"):
                if path.is_file():
                    z.write(path, path.relative_to(stage))
    with zipfile.ZipFile(zip_path) as z:
        if z.testzip() is not None:
            raise RuntimeError("backup zip integrity failed")
    return zip_path


if __name__ == "__main__":
    print("OK ->", create_backup())
