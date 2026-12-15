"""Bildiriş tənzimləmələri servisi — keyword abunəliyi (`data/notify_config.json`)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from ..paths import DATA_ROOT

MAX_KEYWORDS = 30
MAX_LEN = 40
MAX_RULES = 60


def config_path():
    override = os.environ.get("PANEL_NOTIFY_CONFIG", "").strip()
    return Path(override) if override else DATA_ROOT / "data" / "notify_config.json"


def _clean_keywords(keywords: Any, limit: int = MAX_KEYWORDS) -> list[str]:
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
        if len(out) >= limit:
            break
    return out


def get_notify_settings() -> dict[str, Any]:
    path = config_path()
    keywords: list[str] = []
    blacklist: list[str] = []
    boost: list[str] = []
    interest: list[str] = []
    city = ""
    source_types: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            keywords = _clean_keywords(data.get("keywords") or [])
            blacklist = _clean_keywords(data.get("blacklist_keywords") or [], MAX_RULES)
            boost = _clean_keywords(data.get("boost_keywords") or [], MAX_RULES)
            interest = _clean_keywords(data.get("interest_keywords") or [], MAX_RULES)
            city = str(data.get("city") or "").strip()[:60]
            source_types = [
                str(v).strip()
                for v in (data.get("source_types") or [])
                if str(v).strip() in ("jobs_az", "jobs_remote")
            ]
    except (OSError, ValueError):
        keywords = []
    return {
        "keywords": keywords,
        "blacklist_keywords": blacklist,
        "boost_keywords": boost,
        "interest_keywords": interest,
        "city": city,
        "source_types": source_types,
        "path": str(path),
    }


def update_notify_settings(
    keywords: list[str],
    blacklist_keywords: list[str] | None = None,
    boost_keywords: list[str] | None = None,
    interest_keywords: list[str] | None = None,
    city: str | None = None,
    source_types: list[str] | None = None,
) -> dict[str, Any]:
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
    if blacklist_keywords is not None:
        existing["blacklist_keywords"] = _clean_keywords(blacklist_keywords, MAX_RULES)
    else:
        existing["blacklist_keywords"] = _clean_keywords(
            existing.get("blacklist_keywords") or [], MAX_RULES
        )
    if boost_keywords is not None:
        existing["boost_keywords"] = _clean_keywords(boost_keywords, MAX_RULES)
    else:
        existing["boost_keywords"] = _clean_keywords(
            existing.get("boost_keywords") or [], MAX_RULES
        )
    if interest_keywords is not None:
        existing["interest_keywords"] = _clean_keywords(interest_keywords, MAX_RULES)
    else:
        existing["interest_keywords"] = _clean_keywords(
            existing.get("interest_keywords") or [], MAX_RULES
        )
    if city is not None:
        existing["city"] = str(city).strip()[:60]
    else:
        existing["city"] = str(existing.get("city") or "").strip()[:60]
    if source_types is not None:
        existing["source_types"] = [
            str(v).strip() for v in source_types if str(v).strip() in ("jobs_az", "jobs_remote")
        ]
    else:
        existing["source_types"] = [
            str(v).strip()
            for v in (existing.get("source_types") or [])
            if str(v).strip() in ("jobs_az", "jobs_remote")
        ]
    path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "keywords": existing["keywords"],
        "blacklist_keywords": existing["blacklist_keywords"],
        "boost_keywords": existing["boost_keywords"],
        "interest_keywords": existing["interest_keywords"],
        "city": existing["city"],
        "source_types": existing["source_types"],
        "path": str(path),
    }
