"""Köhnə import yolu üçün uyğunluq qatı (deprecated).

Yeni kod birbaşa `app.services.*` və `app.db.*` modullarından istifadə etməlidir.
Bu fayl mövcud skriptlərin (`export_static.py`, köhnə testlər) işləməyə davam etməsi üçün
funksiyaları servis qatına yönləndirir.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .db.connection import ITEMS_DB, LIVE_PATH, state_db_path
from .services import analytics as _analytics
from .services import items as _items
from .services import opportunities as _opportunities
from .services import saved_searches as _saved_searches
from .services import state as _state

OLD_DB: Path = ITEMS_DB
LIVE: Path = LIVE_PATH
OPPORTUNITIES: Path = _opportunities.OPPORTUNITIES
OPPORTUNITIES_DIR: Path = _opportunities.OPPORTUNITIES_DIR


def state_db() -> Path:
    return state_db_path()


def query_items(*args: Any, **kwargs: Any) -> list[dict[str, Any]]:
    return _items.query_items(*args, **kwargs)


def get_item(uid: str) -> dict[str, Any] | None:
    return _items.get_item(uid)


def counts() -> dict[str, dict[str, int]]:
    return _items.counts()


def stats(days: int = 14) -> list[dict[str, Any]]:
    return _items.stats(days)


def run_history(limit: int = 6) -> list[dict[str, Any]]:
    return _items.run_history(limit)


def health() -> dict[str, Any]:
    return _analytics.health()


def clear_catalog_cache() -> None:
    _opportunities.clear_catalog_cache()


def load_opportunities() -> list[dict[str, Any]]:
    return _opportunities.load_opportunities()


def filter_opportunities(*args: Any, **kwargs: Any) -> list[dict[str, Any]]:
    return _opportunities.filter_opportunities(*args, **kwargs)


def opportunity_health() -> dict[str, Any]:
    return _opportunities.opportunity_health()


def deadline_report(max_age_days: int = 30) -> dict[str, Any]:
    return _opportunities.deadline_report(max_age_days)


def opportunity_meta() -> dict[str, Any]:
    return _opportunities.opportunity_meta()


def load_state() -> dict[str, dict[str, str]]:
    return _state.load_state()


def starred_items() -> list[dict[str, Any]]:
    return _state.starred_items()


def state_payload() -> dict[str, Any]:
    return _state.state_payload()


def set_state(
    uid: str,
    field: str,
    value: str,
    item: dict[str, Any] | None = None,
) -> bool:
    return _state.set_state(uid, field, value, item)


def bulk_set_state(updates: list[dict[str, Any]]) -> int:
    return _state.bulk_set_state(updates)


def status_history(limit: int = 50) -> list[dict[str, Any]]:
    return _state.status_history(limit)


def state_summary() -> dict[str, Any]:
    return _state.state_summary()


def list_saved_searches() -> list[dict[str, Any]]:
    return _saved_searches.list_saved_searches()


def upsert_saved_search(name: str, params: dict[str, Any]) -> dict[str, Any]:
    return _saved_searches.upsert_saved_search(name, params)


def delete_saved_search(search_id: int) -> bool:
    return _saved_searches.delete_saved_search(search_id)


__all__ = [
    "LIVE",
    "OLD_DB",
    "OPPORTUNITIES",
    "OPPORTUNITIES_DIR",
    "bulk_set_state",
    "clear_catalog_cache",
    "counts",
    "deadline_report",
    "delete_saved_search",
    "filter_opportunities",
    "get_item",
    "health",
    "list_saved_searches",
    "load_opportunities",
    "load_state",
    "opportunity_health",
    "opportunity_meta",
    "query_items",
    "run_history",
    "set_state",
    "starred_items",
    "state_db",
    "state_payload",
    "state_summary",
    "stats",
    "status_history",
    "upsert_saved_search",
]
