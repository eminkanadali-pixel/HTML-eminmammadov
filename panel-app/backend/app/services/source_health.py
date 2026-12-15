"""Mənbə sağlamlığı servisi — `source_runs` telemetriyası əsasında real monitorinq."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from ..db.connection import state_connection
from ..paths import DATA_ROOT

DEFAULT_INTERVAL_MINUTES = 120
SOURCE_INTERVALS: dict[str, int] = {
    "Kapital Bank": 180,
    "Azercell": 180,
    "Xalq Bank": 180,
    "PAŞA Bank": 180,
    "Wolt": 180,
    "HN": 60,
    "HNNew": 60,
}
SOURCE_URLS: dict[str, str] = {}
EXCLUDED_SOURCES = {"Tap.az"}
EXCLUDED_COMPANIES = {"Fərdi işəgötürən", "Tap.az işəgötürən"}


def _registry_sources() -> list[dict[str, Any]]:
    path = Path(DATA_ROOT) / "data" / "sources.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data.get("sources", []) if isinstance(data, dict) else data
    except (OSError, ValueError):
        rows = []
    out: list[dict[str, Any]] = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not row.get("enabled", True):
            continue
        name = str(row.get("name") or "").strip()
        if not name or name in EXCLUDED_SOURCES:
            continue
        out.append(row)
    return out


def _parse_stamp(value: str) -> datetime | None:
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(str(value or "")[:19], fmt)
        except ValueError:
            continue
    return None


def _fmt(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M")


def _load_runs() -> list[dict[str, Any]]:
    with state_connection() as conn:
        try:
            rows = conn.execute("SELECT * FROM source_runs ORDER BY id DESC LIMIT 2000").fetchall()
        except Exception:  # noqa: BLE001 - cədvəl hələ yaranmayıbsa
            return []
    return [dict(row) for row in rows]


def source_health() -> dict[str, Any]:
    runs = _load_runs()
    registry = _registry_sources()
    latest: dict[str, dict[str, Any]] = {}
    last_success: dict[str, dict[str, Any]] = {}
    last_error: dict[str, dict[str, Any]] = {}
    error_count: dict[str, int] = {}
    now = datetime.now()

    for row in runs:
        source = str(row.get("source") or "")
        if not source or source in EXCLUDED_SOURCES:
            continue
        if source not in latest:
            latest[source] = row
        if row.get("ok") and source not in last_success:
            last_success[source] = row
        if not row.get("ok"):
            error_count[source] = error_count.get(source, 0) + 1
            if source not in last_error:
                last_error[source] = row

    items: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for spec in registry:
        source = str(spec.get("name") or "").strip()
        if not source or source in seen_names:
            continue
        seen_names.add(source)
        interval = int(SOURCE_INTERVALS.get(source, DEFAULT_INTERVAL_MINUTES))
        last = latest.get(source)
        ok_row = last_success.get(source)
        err_row = last_error.get(source)
        success_dt = _parse_stamp(ok_row.get("finished", "")) if ok_row else None
        error_dt = _parse_stamp(err_row.get("finished", "")) if err_row else None
        last_dt = _parse_stamp(last.get("finished", "")) if last else None
        if last_dt is None and last:
            last_dt = _parse_stamp(last.get("started", ""))
        next_update = success_dt + timedelta(minutes=interval) if success_dt else None
        active = bool(last and last.get("ok"))
        status = "ok" if active else ("error" if last else "pending")
        if success_dt is not None and active and now - success_dt > timedelta(minutes=interval * 3):
            status = "stale"
            active = False
        items.append(
            {
                "source": source,
                "source_type": str(spec.get("type") or "news"),
                "category": str(spec.get("category") or ""),
                "source_url": str(
                    spec.get("home") or spec.get("url") or SOURCE_URLS.get(source, "")
                ),
                "active": active,
                "status": status,
                "enabled": True,
                "last_run_at": _fmt(last_dt) if last_dt else "",
                "last_success": _fmt(success_dt) if success_dt else "",
                "last_error": str(err_row.get("error") or "") if err_row else "",
                "last_error_at": _fmt(error_dt) if error_dt else "",
                "error_count": int(error_count.get(source, 0)),
                "new_items": int((last or {}).get("items_new") or 0),
                "items_found": int((last or {}).get("items_found") or 0),
                "http_status": (last or {}).get("http_status"),
                "duration_ms": int((last or {}).get("duration_ms") or 0),
                "interval_minutes": interval,
                "next_update": _fmt(next_update) if next_update else "",
            }
        )

    vacancy = sorted(
        [row for row in items if row["source_type"] == "vacancy"],
        key=lambda row: (0 if row["status"] == "error" else 1, row["source"].lower()),
    )
    news = sorted(
        [row for row in items if row["source_type"] != "vacancy"],
        key=lambda row: (0 if row["status"] == "error" else 1, row["source"].lower()),
    )
    healthy = sum(1 for row in items if row["status"] in ("ok", "stale"))
    failing = sum(1 for row in items if row["status"] == "error")
    return {
        "generated_at": _fmt(now),
        "total": len(items),
        "healthy": healthy,
        "failing": failing,
        "vacancy_total": len(vacancy),
        "news_total": len(news),
        "vacancy": vacancy,
        "news": news,
        "items": vacancy + news,
    }
