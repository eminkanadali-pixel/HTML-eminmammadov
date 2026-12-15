"""Bildiriş tənzimləmələri servisi — keyword abunəliyi (`data/notify_config.json`)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from ..paths import DATA_ROOT

MAX_KEYWORDS = 30
MAX_LEN = 40


def config_path():
    override = os.environ.get("PANEL_NOTIFY_CONFIG", "").strip()
    return Path(override) if override else DATA_ROOT / "data" / "notify_config.json"


def _clean_keywords(keywords: Any) -> list[str]:
    if isinstance(keywords, str):
        raw = keywords.split(",")
    elif isinstance(keywords, list):
        raw = keywords
    else:
        raw = []
    out: list[str] = []
    for item in raw:
        word = " ".join(str(item).strip().lower().split())[:MAX_LEN]
        if word and word not in out:
            out.append(word)
        if len(out) >= MAX_KEYWORDS:
            break
    return out


def get_notify_settings() -> dict[str, Any]:
    path = config_path()
    keywords: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            keywords = _clean_keywords(data.get("keywords") or [])
    except (OSError, ValueError):
        keywords = []
    return {"keywords": keywords, "path": str(path)}


def update_notify_settings(keywords: list[str]) -> dict[str, Any]:
    cleaned = _clean_keywords(keywords)
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[str, Any] = {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(loaded, dict):
            existing = loaded
    except (OSError, ValueError):
        existing = {}
    existing["keywords"] = cleaned
    path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"keywords": cleaned, "path": str(path)}
