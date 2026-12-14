"""Xaricdə iş/təhsil kataloqu servisi (JSON kataloq, mtime əsaslı keş)."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from ..paths import APP_DATA

OPPORTUNITIES = APP_DATA / "opportunities.json"
OPPORTUNITIES_DIR = APP_DATA / "opportunities"

_CATALOG_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}


def clear_catalog_cache() -> None:
    """Testlər və ya əl ilə yeniləmə üçün kataloq keşini təmizləyir."""
    _CATALOG_CACHE.clear()


def _read_catalog_file(path: Path) -> list[dict[str, Any]]:
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return []
    cached = _CATALOG_CACHE.get(str(path))
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = [row for row in data if isinstance(row, dict)] if isinstance(data, list) else []
    _CATALOG_CACHE[str(path)] = (mtime, rows)
    return rows


def load_opportunities() -> list[dict[str, Any]]:
    files = sorted(OPPORTUNITIES_DIR.glob("*.json")) if OPPORTUNITIES_DIR.exists() else []
    if not files and OPPORTUNITIES.exists():
        files = [OPPORTUNITIES]
    rows: list[dict[str, Any]] = []
    for path in files:
        rows.extend(_read_catalog_file(path))
    return rows


def parse_deadline(value: Any) -> date | None:
    raw = str(value or "").strip()
    if len(raw) < 10:
        return None
    try:
        return datetime.strptime(raw[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _is_expired(row: dict[str, Any]) -> bool:
    deadline = parse_deadline(row.get("deadline"))
    return bool(deadline and deadline < date.today())


def filter_opportunities(
    kind: str | None = None,
    q: str = "",
    country: str = "",
    level: str = "",
    funding: str = "",
    language: str = "",
    employment: str = "",
    visa: str = "",
    category: str = "",
    verified: bool = False,
    deadline_days: int = 0,
) -> list[dict[str, Any]]:
    rows = load_opportunities()
    today = date.today()
    limit_day = today + timedelta(days=int(deadline_days)) if deadline_days else None
    needle = q.lower()
    out: list[dict[str, Any]] = []
    for row in rows:
        if row.get("status", "active") == "archived" or _is_expired(row):
            continue
        if kind and row.get("kind") != kind:
            continue
        if verified and not row.get("verified"):
            continue
        if limit_day:
            deadline = parse_deadline(row.get("deadline"))
            if not (deadline and today <= deadline <= limit_day):
                continue
        if country and row.get("country") != country:
            continue
        if level and level not in (row.get("levels") or []):
            continue
        if funding and row.get("funding_type") != funding:
            continue
        if language and row.get("language") != language:
            continue
        if employment and row.get("employment_type") != employment:
            continue
        if visa and row.get("visa_sponsorship") != visa:
            continue
        if category and row.get("category") != category:
            continue
        if needle and needle not in json.dumps(row, ensure_ascii=False).lower():
            continue
        out.append(row)
    return sorted(
        out,
        key=lambda r: (
            not r.get("featured", False),
            str(r.get("country", "")),
            str(r.get("title", "")),
        ),
    )


def opportunity_health() -> dict[str, Any]:
    rows = load_opportunities()
    today = date.today()
    soon = today + timedelta(days=7)
    active = archived = expired = expiring = verified = stale = 0
    last_checked: list[str] = []
    for row in rows:
        if row.get("status", "active") == "archived":
            archived += 1
            continue
        deadline = parse_deadline(row.get("deadline"))
        if deadline and deadline < today:
            expired += 1
            continue
        active += 1
        if deadline and today <= deadline <= soon:
            expiring += 1
        if row.get("verified"):
            verified += 1
        checked = parse_deadline(row.get("deadline_checked"))
        if not checked or (today - checked).days > 30:
            stale += 1
        if row.get("last_checked"):
            last_checked.append(str(row["last_checked"]))
    return {
        "total": len(rows),
        "active": active,
        "archived": archived,
        "expired": expired,
        "expiring_soon": expiring,
        "verified": verified,
        "stale": stale,
        "last_checked": min(last_checked) if last_checked else "",
    }


def deadline_report(max_age_days: int = 30) -> dict[str, Any]:
    """Kataloqda tarix məlumatının təzəliyi hesabatı (uydurma tarix yoxdur)."""
    today = date.today()
    max_age = int(max_age_days)
    stale: list[dict[str, Any]] = []
    expired: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    rows = [r for r in load_opportunities() if r.get("status", "active") != "archived"]
    for row in rows:
        checked = parse_deadline(row.get("deadline_checked"))
        age = (today - checked).days if checked else None
        entry = {
            "id": row.get("id"),
            "title": row.get("title"),
            "kind": row.get("kind"),
            "deadline": row.get("deadline"),
            "deadline_checked": row.get("deadline_checked"),
            "days_since_check": age,
        }
        if age is None or age > max_age:
            stale.append(entry)
        deadline = parse_deadline(row.get("deadline"))
        if deadline and deadline < today:
            expired.append(entry)
        if not deadline:
            missing.append(entry)
    return {
        "total": len(rows),
        "max_age_days": max_age,
        "stale": stale,
        "expired": expired,
        "missing_iso": missing,
    }


def opportunity_meta() -> dict[str, Any]:
    rows = load_opportunities()
    return {
        "countries": sorted({r.get("country") for r in rows if r.get("country")}),
        "levels": sorted({x for r in rows for x in (r.get("levels") or [])}),
        "funding": sorted({r.get("funding_type") for r in rows if r.get("funding_type")}),
        "languages": sorted({r.get("language") for r in rows if r.get("language")}),
        "employment": sorted({r.get("employment_type") for r in rows if r.get("employment_type")}),
        "visa": sorted({r.get("visa_sponsorship") for r in rows if r.get("visa_sponsorship")}),
        "categories": sorted({r.get("category") for r in rows if r.get("category")}),
        "kinds": ["job", "education"],
    }
