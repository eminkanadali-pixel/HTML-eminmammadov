"""Qayda əsaslı "Sənə uyğun vakansiyalar" — CV balı yoxdur, izah edilə bilən uyğunluq."""

from __future__ import annotations

from typing import Any

from . import items as items_service
from . import settings as settings_service

GENERIC_COMPANIES = {"fərdi işəgötürən", "tap.az işəgötürən", "gizli", "confidential"}
KIND_LABELS = {"jobs_az": "Yerli vakansiya", "jobs_remote": "Uzaqdan / xarici"}


def recommend_rules(limit: int = 8) -> dict[str, Any]:
    cfg = settings_service.get_notify_settings()
    interest = [
        str(k).strip().lower() for k in (cfg.get("interest_keywords") or []) if str(k).strip()
    ]
    city = str(cfg.get("city") or "").strip()
    city_low = city.lower()
    blacklist = [
        str(k).strip().lower() for k in (cfg.get("blacklist_keywords") or []) if str(k).strip()
    ]
    boost = [str(k).strip().lower() for k in (cfg.get("boost_keywords") or []) if str(k).strip()]
    source_types = [str(v) for v in (cfg.get("source_types") or []) if str(v) in KIND_LABELS]
    has_rules = bool(interest or city_low or source_types)
    if not has_rules:
        return {
            "items": [],
            "total": 0,
            "needs_settings": True,
            "has_rules": False,
            "settings": cfg,
        }
    pool: list[dict[str, Any]] = []
    if not source_types or "jobs_az" in source_types:
        pool.extend(items_service.query_items(kind="jobs_az", limit=500))
    if not source_types or "jobs_remote" in source_types:
        pool.extend(items_service.query_items(kind="jobs_remote", limit=500))
    ranked: list[tuple[int, int, dict[str, Any]]] = []
    for row in pool:
        company = str(row.get("company") or "").strip()
        if company.lower() in GENERIC_COMPANIES:
            continue
        title = str(row.get("title") or "")
        blob = " ".join(
            [title, company, str(row.get("tags") or ""), str(row.get("description") or "")]
        ).lower()
        if any(word in blob for word in blacklist):
            continue
        if city_low:
            hay = " ".join([str(row.get("location") or ""), title, company]).lower()
            if city_low not in hay:
                continue
        keyword_hits: list[str] = []
        if interest:
            for keyword in interest:
                if keyword in blob:
                    keyword_hits.append(keyword)
            if not keyword_hits:
                continue
        reasons: list[str] = []
        for keyword in keyword_hits[:3]:
            reasons.append(f"açar söz: {keyword}")
            if keyword in company.lower():
                reasons.append(f"şirkət: {company}")
        if city_low:
            reasons.append(f"şəhər: {city}")
        reasons.append(f"mənbə növü: {KIND_LABELS.get(str(row.get('kind')), row.get('kind'))}")
        boost_hits = sum(1 for word in boost if word in blob)
        if boost_hits:
            reasons.append(f"üstünlük sözü: {boost_hits} uyğunluq")
        item = dict(row)
        item["rule_reasons"] = reasons[:6]
        item["match_score"] = None
        item.pop("match_reasons", None)
        ranked.append((len(keyword_hits) + boost_hits, int(row.get("published_ts") or 0), item))
    ranked.sort(key=lambda entry: (entry[0], entry[1]), reverse=True)
    items = [entry[2] for entry in ranked[: max(1, int(limit))]]
    return {
        "items": items,
        "total": len(ranked),
        "needs_settings": False,
        "has_rules": True,
        "settings": cfg,
    }
