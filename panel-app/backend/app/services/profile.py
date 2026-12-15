"""Profil və uyğunluq balı servisi (CV profili əsasında vakansiya uyğunluğu)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from ..db.connection import state_connection

EMPTY_PROFILE: dict[str, Any] = {
    "full_name": "",
    "headline": "",
    "skills": [],
    "experience_years": 0,
    "languages": [],
    "remote_pref": "",
    "location": "",
    "min_salary": 0,
    "updated_at": "",
}

STOP_WORDS = {
    "və",
    "ilə",
    "üçün",
    "olan",
    "tələb",
    "olunur",
    "iş",
    "işçi",
    "vakansiya",
    "the",
    "and",
    "for",
    "with",
    "job",
    "work",
    "from",
    "that",
    "this",
    "are",
}


def _split_list(raw: Any) -> list[str]:
    if isinstance(raw, list):
        items = [str(x).strip() for x in raw]
    else:
        text = str(raw or "").replace(";", ",")
        items = [part.strip() for part in re.split(r"[,\n]+", text)]
    seen: list[str] = []
    for item in items:
        clean = re.sub(r"\s+", " ", item).strip()
        if clean and clean.lower() not in (s.lower() for s in seen):
            seen.append(clean[:40])
    return seen[:30]


def get_profile() -> dict[str, Any]:
    with state_connection() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    if row is None:
        return dict(EMPTY_PROFILE)
    return {
        "full_name": str(row["full_name"] or ""),
        "headline": str(row["headline"] or ""),
        "skills": _split_list(row["skills"]),
        "experience_years": int(row["experience_years"] or 0),
        "languages": _split_list(row["languages"]),
        "remote_pref": str(row["remote_pref"] or ""),
        "location": str(row["location"] or ""),
        "min_salary": int(row["min_salary"] or 0),
        "updated_at": str(row["updated_at"] or ""),
    }


def save_profile(payload: dict[str, Any]) -> dict[str, Any]:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    skills = _split_list(payload.get("skills") or [])
    languages = _split_list(payload.get("languages") or [])
    values = (
        str(payload.get("full_name") or "")[:120],
        str(payload.get("headline") or "")[:160],
        ", ".join(skills),
        max(0, min(60, int(payload.get("experience_years") or 0))),
        ", ".join(languages),
        str(payload.get("remote_pref") or "")[:20],
        str(payload.get("location") or "")[:80],
        max(0, int(payload.get("min_salary") or 0)),
        stamp,
    )
    with state_connection() as conn:
        conn.execute(
            "INSERT INTO profile (id, full_name, headline, skills, experience_years, "
            "languages, remote_pref, location, min_salary, updated_at) "
            "VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET full_name=excluded.full_name, "
            "headline=excluded.headline, skills=excluded.skills, "
            "experience_years=excluded.experience_years, languages=excluded.languages, "
            "remote_pref=excluded.remote_pref, location=excluded.location, "
            "min_salary=excluded.min_salary, updated_at=excluded.updated_at",
            values,
        )
        conn.commit()
    return get_profile()


def clear_profile() -> None:
    with state_connection() as conn:
        conn.execute("DELETE FROM profile WHERE id = 1")
        conn.commit()


def has_profile_data(profile: dict[str, Any]) -> bool:
    return bool(profile.get("skills") or profile.get("headline") or profile.get("full_name"))


def _tokens(text: str) -> list[str]:
    return [
        word
        for word in re.findall(r"[a-zəğıöşüç0-9+#.]+", (text or "").lower())
        if len(word) >= 2 and word not in STOP_WORDS
    ]


def match_score(item: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    """Elanı profilə uyğunlaşdırır: 0-100 bal + səbəblər siyahısı."""
    if not has_profile_data(profile):
        return {"score": 0, "reasons": []}
    kind = str(item.get("kind") or "")
    if not kind.startswith("jobs"):
        return {"score": 0, "reasons": []}
    title = str(item.get("title") or "")
    tags = str(item.get("tags") or "")
    description = str(item.get("description") or "")
    company = str(item.get("company") or "")
    blob = " ".join((title, tags, description, company)).lower()
    tokens = set(_tokens(" ".join((title, tags, description))))
    reasons: list[str] = []
    score = 0

    skills = [str(s) for s in profile.get("skills") or [] if str(s).strip()]
    if skills:
        matched: list[str] = []
        for skill in skills:
            needle = skill.lower().strip()
            if not needle:
                continue
            if (" " in needle or "-" in needle) and needle in blob:
                matched.append(skill)
            elif needle in tokens or needle in blob:
                matched.append(skill)
        if matched:
            ratio = min(1.0, len(matched) / min(4, len(skills)))
            points = int(20 + 38 * ratio)
            score += points
            reasons.append("Bacarıqlar uyğundur: " + ", ".join(matched[:4]))
        else:
            reasons.append("Bacarıq uyğunluğu tapılmadı")

    headline = str(profile.get("headline") or "").strip()
    if headline:
        h_tokens = {w for w in _tokens(headline) if len(w) > 3}
        overlap = h_tokens & tokens
        if overlap:
            score += min(20, 8 + 4 * len(overlap))
            reasons.append("Vəzifə istiqaməti uyğundur: " + ", ".join(sorted(overlap)[:3]))

    remote_pref = str(profile.get("remote_pref") or "").lower()
    is_remote = kind == "jobs_remote" or any(w in blob for w in ("remote", "uzaqdan", "distant"))
    if remote_pref in ("remote", "hybrid", "ofis", "onsite"):
        if remote_pref == "remote" and is_remote:
            score += 12
            reasons.append("Remote iş üstünlüyünə uyğundur")
        elif remote_pref == "ofis" and not is_remote:
            score += 6
            reasons.append("Ofis işi üstünlüyünə uyğundur")
        elif remote_pref == "hybrid":
            score += 4
        elif remote_pref == "remote" and not is_remote:
            score -= 6

    pref_location = str(profile.get("location") or "").strip().lower()
    item_location = str(item.get("location") or "").lower()
    if pref_location and item_location and pref_location in item_location:
        score += 8
        reasons.append("Yerləşmə uyğundur")

    min_salary = int(profile.get("min_salary") or 0)
    if min_salary:
        salary_text = str(item.get("salary") or "")
        match = re.search(r"(\d[\d\s]{2,})", salary_text)
        if match:
            try:
                amount = int(re.sub(r"\D", "", match.group(1)))
                if amount >= min_salary:
                    score += 8
                    reasons.append("Maaş gözləntisini qarşılayır")
                else:
                    score -= 4
                    reasons.append("Maaş gözləntisindən aşağıdır")
            except ValueError:
                pass

    published_ts = int(item.get("published_ts") or 0)
    if published_ts and datetime.now().timestamp() - published_ts <= 14 * 86400:
        score += 4
        reasons.append("Yeni elandır")

    experience = int(profile.get("experience_years") or 0)
    if experience and re.search(r"senior|lead|baş\b", title.lower()) and experience < 2:
        score -= 5

    clamped = max(0, min(100, int(round(score))))
    return {"score": clamped, "reasons": reasons[:5]}


def enrich_with_match(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    profile = get_profile()
    if not has_profile_data(profile):
        return items
    out: list[dict[str, Any]] = []
    for row in items:
        item = dict(row)
        result = match_score(item, profile)
        item["match_score"] = result["score"]
        item["match_reasons"] = result["reasons"]
        out.append(item)
    return out


def recommendations(limit: int = 12) -> dict[str, Any]:
    from . import items as items_service

    profile = get_profile()
    if not has_profile_data(profile):
        return {"items": [], "profile": profile, "has_profile": False}
    rows = items_service.query_items(kind="jobs_az", limit=400)
    rows.extend(items_service.query_items(kind="jobs_remote", limit=400))
    enriched = []
    for row in rows:
        result = match_score(row, profile)
        if result["score"] < 10:
            continue
        item = dict(row)
        item["match_score"] = result["score"]
        item["match_reasons"] = result["reasons"]
        enriched.append(item)
    enriched.sort(
        key=lambda r: (int(r.get("match_score") or 0), int(r.get("published_ts") or 0)),
        reverse=True,
    )
    return {"items": enriched[: max(1, int(limit))], "profile": profile, "has_profile": True}
