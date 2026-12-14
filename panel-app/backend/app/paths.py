"""Layihə kökünün və backend qovluqlarının vahid hesablanması.

Frozen (PyInstaller) `.exe` rejimində modul yolu temp qovluğuna düşdüyü üçün
kök `PANEL_ROOT` mühit dəyişəni ilə verilir. Adi işləmədə kök bu fayldan
(`panel-app/backend/app/paths.py`) yuxarı 3 səviyyədir.
"""

import os
from pathlib import Path


def _detect_root() -> Path:
    override = os.environ.get("PANEL_ROOT", "").strip()
    if override:
        return Path(override).resolve()
    return Path(__file__).resolve().parents[3]


ROOT = _detect_root()
APP_DIR = ROOT / "panel-app"
APP_DATA = APP_DIR / "data"
