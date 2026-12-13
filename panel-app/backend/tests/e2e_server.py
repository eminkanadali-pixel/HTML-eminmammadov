"""Isolated backend for Playwright E2E: fresh state DB, never touches real app.db."""

import os
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE.parent))
STATE_DIR = BASE / ".e2e"
STATE_DB = STATE_DIR / "app.db"

shutil.rmtree(STATE_DIR, ignore_errors=True)
STATE_DIR.mkdir(parents=True, exist_ok=True)
os.environ["PANEL_APP_DB"] = str(STATE_DB)

import uvicorn  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=int(os.environ.get("E2E_PORT", "8790")),
        log_level="warning",
    )
