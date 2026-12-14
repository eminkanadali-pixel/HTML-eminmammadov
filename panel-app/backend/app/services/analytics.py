"""Analitika və sağlamlıq servisi — dashboard xülasəsi, mənbə statistikası."""

from __future__ import annotations

import json
from typing import Any

from ..db.connection import LIVE_PATH, items_connection
from . import items as items_service
from . import opportunities as opportunities_service


def health() -> dict[str, Any]:
    db_ok = False
    with items_connection() as conn:
        if conn is not None:
            try:
                conn.execute("SELECT 1").fetchone()
                db_ok = True
            except Exception:  # noqa: BLE001 - DB vəziyyəti health cavabına yazılır
                db_ok = False
    generated = ""
    if LIVE_PATH.exists():
        try:
            payload = json.loads(LIVE_PATH.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                generated = str(payload.get("generated_at", ""))
        except (OSError, ValueError):
            pass
    return {
        "database": "ok" if db_ok else "error",
        "generated_at": generated,
        "items": items_service.counts(),
        "opportunities": len(opportunities_service.filter_opportunities()),
    }


def source_stats(limit: int = 50) -> dict[str, Any]:
    rows = items_service.source_stats(limit)
    return {"total": len(rows), "items": rows}


def dashboard_summary() -> dict[str, Any]:
    """Bir çağırışda dashboard üçün bütün analitika məlumatı."""
    from . import state as state_service

    health_data = health()
    return {
        "generated_at": health_data.get("generated_at", ""),
        "database": health_data.get("database", "error"),
        "counts": health_data.get("items", {}),
        "stats": items_service.stats(14),
        "runs": items_service.run_history(6),
        "sources": items_service.source_stats(8),
        "freshness": items_service.freshness(),
        "state": state_service.state_summary(),
        "opportunities": opportunities_service.opportunity_health(),
    }
