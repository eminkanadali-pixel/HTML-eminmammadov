#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Statik sayt (GitHub Pages) üçün ictimai JSON snapshot ixrac edir.

    python panel-app/tools/export_static.py
    python panel-app/tools/export_static.py --out panel-app/frontend/public/api

Şəxsi sahələr (ulduz, oxunmuş, status, uyğunluq balı) və
`public_excluded_sources` / `public_exclude_kinds` siyahıları çıxarılır.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "panel-app" / "backend"))
sys.path.insert(0, str(ROOT / "tools"))

from app.config import settings  # noqa: E402
from app.services import analytics as analytics_service  # noqa: E402
from app.services import items as items_service  # noqa: E402
from app.services import opportunities as opportunities_service  # noqa: E402
from common import LEGACY_JOB_SOURCES, load_config  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
from company_sources import COMPANY_SOURCE_NAMES  # noqa: E402

PERSONAL_FIELDS = ("star", "is_read", "status", "score")
DEFAULT_OUT = ROOT / "panel-app" / "frontend" / "public" / "api"


def _is_public_job(row: dict, excluded_sources: set[str]) -> bool:
    kind = str(row.get("kind") or "")
    source = str(row.get("source") or "")
    if not kind.startswith("jobs"):
        return True
    if source in LEGACY_JOB_SOURCES or source in excluded_sources:
        return False
    return source in COMPANY_SOURCE_NAMES


def _too_old(row: dict, job_days: int, content_days: int) -> bool:
    ts = int(row.get("published_ts") or 0)
    if ts <= 0:
        return False
    kind = str(row.get("kind") or "")
    days = job_days if kind.startswith("jobs") else content_days
    return ts < time.time() - days * 86400


def _public_items(
    excluded_sources: set[str],
    exclude_kinds: set[str],
    job_max_age_days: int = 90,
    content_max_age_days: int = 180,
) -> list[dict]:
    rows = items_service.query_items(kind="all", limit=100000)
    out: list[dict] = []
    for row in rows:
        if row.get("kind") in exclude_kinds:
            continue
        if row.get("source") in excluded_sources:
            continue
        if not _is_public_job(row, excluded_sources):
            continue
        if _too_old(row, job_max_age_days, content_max_age_days):
            continue
        item = dict(row)
        for field in PERSONAL_FIELDS:
            item.pop(field, None)
        out.append(item)
    return out


def _counts(items: list[dict], opp_jobs: list[dict], opp_edu: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for item in items:
        kind = str(item.get("kind") or "other")
        entry = out.setdefault(kind, {"total": 0, "new": 0})
        entry["total"] += 1
        if item.get("is_new"):
            entry["new"] += 1
    items_total = sum(v["total"] for v in out.values())
    out["abroad_jobs"] = {"total": len(opp_jobs), "new": 0}
    out["abroad_education"] = {"total": len(opp_edu), "new": 0}
    out["all"] = {"total": items_total, "new": 0}
    out["applied"] = {"total": 0, "new": 0}
    return out


def _stats(items: list[dict], days: int = 14) -> list[dict]:
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    agg: dict[tuple[str, str], int] = {}
    for item in items:
        day = str(item.get("first_seen") or "")[:10]
        if not day or day < cutoff:
            continue
        key = (day, str(item.get("kind") or "other"))
        agg[key] = agg.get(key, 0) + 1
    return [{"d": d, "kind": k, "c": c} for (d, k), c in sorted(agg.items())]


def _write(path: Path, payload: object) -> int:
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return path.stat().st_size


def build(out_dir: Path) -> dict[str, int]:
    cfg = load_config(str(ROOT / "data" / "config.json"))
    excluded_sources = {str(s) for s in (cfg.get("public_excluded_sources") or []) if s}
    exclude_kinds = {str(k) for k in (cfg.get("public_exclude_kinds") or []) if k}

    items = _public_items(
        excluded_sources,
        exclude_kinds,
        job_max_age_days=int(cfg.get("job_max_age_days", 90)),
        content_max_age_days=int(cfg.get("content_max_age_days", 180)),
    )
    opportunities = opportunities_service.filter_opportunities()
    opp_jobs = [row for row in opportunities if row.get("kind") == "job"]
    opp_edu = [row for row in opportunities if row.get("kind") == "education"]
    counts = _counts(items, opp_jobs, opp_edu)
    health_data = analytics_service.health()
    generated_at = health_data.get("generated_at") or datetime.now().strftime("%Y-%m-%d %H:%M")

    out_dir.mkdir(parents=True, exist_ok=True)
    files: dict[str, object] = {
        "health.json": {
            "status": "ok",
            "service": settings.app_name,
            "version": settings.version,
            "database": "ok",
            "generated_at": generated_at,
            "items": {k: v for k, v in counts.items() if k in ("news_az", "news_tech", "jobs_az", "jobs_remote", "learning", "places")},
            "opportunities": len(opportunities),
        },
        "counts.json": {"ok": True, "counts": counts, "generated_at": generated_at},
        "stats.json": {
            "ok": True,
            "stats": _stats(items),
            "counts": counts,
            "runs": items_service.run_history(6),
        },
        "items.json": {"ok": True, "items": items, "counts": counts},
        "opportunities.json": {
            "ok": True,
            "items": opportunities,
            "total": len(opportunities),
            "meta": opportunities_service.opportunity_meta(),
        },
        "opportunity-health.json": {"ok": True, **opportunities_service.opportunity_health()},
        "meta.json": {"ok": True, **opportunities_service.opportunity_meta()},
        "state.json": {"ok": True, "state": {}, "items": []},
        "status-history.json": {"ok": True, "items": []},
    }

    sizes: dict[str, int] = {}
    for name, payload in files.items():
        sizes[name] = _write(out_dir / name, payload)
    return sizes


def main() -> int:
    parser = argparse.ArgumentParser(description="Statik API snapshot-ı ixrac et")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="Çıxış qovluğu")
    args = parser.parse_args()

    out_dir = Path(args.out)
    sizes = build(out_dir)
    print(f"Statik snapshot hazırdır: {out_dir}")
    for name, size in sizes.items():
        print(f"  {name:26s} {size / 1024:8.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
