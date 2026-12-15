# -*- coding: utf-8 -*-
"""Xəbər keyfiyyət filtri — mənasız/klikbeyt xəbərləri süzgəcdən keçirir.

Prinsip:
  * Xəbərin başlığı karyera, iqtisadiyyat, texnologiya, təhsil və ya bizneslə
    əlaqəlidirsə saxlanılır.
  * Futbol, şou-biznes, kriminal, hava proqnozu kimi mövzular atılır.
  * Hər mənbədən maksimum `per_source` xəbər götürülür (bir sayt dominantlıq etməsin).
"""

from __future__ import annotations

import re
from typing import Any

from common import clean

AZ_RELEVANT = (
    "iqtisadiyyat", "biznes", "şirkət", "bank", "maliyyə", "investisiya", "büdcə",
    "vergi", "gömrük", "ticarət", "ixrac", "idxal", "sənaye", "enerji", "aqro",
    "kənd təsərrüfatı", "turizm", "logistika", "nəqliyyat", "tikinti", "daşınmaz",
    "texnologiya", "texnoloji", "rəqəmsal", "rəqəmsallaşma", "startap", "startup",
    "innovasiya", "süni intellekt", "proqram", "proqramçı", "kiber", "internet",
    "onlayn", "elektron", "e-hökumət", "mygov", "bulud", "data", "telekom",
    "operator", "təhsil", "universitet", "tələbə", "təqaüd", "kurs", "təlim",
    "iş", "vakansiya", "karyera", "əmək", "məşğulluq", "əmək haqqı", "işsizlik",
    "miqrasiya", "qanun", "layihə", "tender", "sərmayə", "ixracat", "istehsal",
    "azad sahibkarlıq", "sahibkar", "market", "infrastruktur", "hava limanı",
    "liman", "dəmir yolu", "enerji", "neft", "qaz", "günəş", "külək",
)
AZ_NEGATIVE = (
    "futbol", "çempionat", "matç", "qol vurdu", "boks", "güləş", "oyunçu",
    "müğənni", "aktrisa", "aktyor", "şou", "toy", "nişan", "ulduz həyatı",
    "qəza", "qətl", "cinayət", "oğurluq", "dava", "həbs", "narkotik",
    "hava proqnozu", "hava haqqında", "temperatur", "yağış", "qar yağacaq",
    "burc", "horoskop", "lotereya", "reklam", "sifarişlə",
    "sıxlıq", "tıxac", "yollarında", "tramp", "ərdoğan", "israil", "livan",
    "iran", "hizbullah", "prezident", "hücum", "müharibə", "sülh", "danışıqlar",
    "səfir", "nato", "sosial media",
)
TECH_RELEVANT = (
    "ai", "artificial intelligence", "süni intellekt", "ml", "machine learning",
    "developer", "software", "proqram", "python", "javascript", "typescript", "rust",
    "golang", "cloud", "bulud", "devops", "kubernetes", "docker", "linux",
    "cyber", "security", "təhlükəsizlik", "data", "database", "sql", "api",
    "startup", "startup", "tech", "texnologiya", "texnoloji", "rəqəmsal",
    "smartphone", "mobil", "android", "ios", "apple", "google", "microsoft",
    "openai", "chatgpt", "llm", "model", "robot", "chip", "çip", "quantum",
    "kvant", "web", "app", "platform", "open source", "github", "gitlab",
    "browser", "brauzer", "server", "network", "şəbəkə", "internet",
)
TECH_NEGATIVE = (
    "deal", "discount", "promo code", "coupon", "best buy", "black friday",
    "horoscope", "celebrity", "kardashian", "sports", "football",
)


def _word_match(keyword: str, blob: str) -> bool:
    word = keyword.lower()
    if len(word) <= 3:
        return re.search(r"(?<![a-z0-9əğıöşüç])%s(?![a-z0-9əğıöşüç])" % re.escape(word), blob) is not None
    return word in blob


def score_news(title: str, kind: str = "news_az") -> int:
    """0 = atılmalı, 1..100 = müvafiqliyin gücü."""
    blob = clean(title or "").lower()
    if not blob:
        return 0
    if kind == "news_tech":
        relevant, negative = TECH_RELEVANT, TECH_NEGATIVE
    else:
        relevant, negative = AZ_RELEVANT, AZ_NEGATIVE
    if any(_word_match(word, blob) for word in negative):
        return 0
    hits = [word for word in relevant if _word_match(word, blob)]
    if not hits:
        return 0
    score = min(100, 35 + 20 * len(hits))
    if kind == "news_tech" and any(w in blob for w in ("ai", "süni intellekt", "security", "cloud")):
        score = min(100, score + 15)
    return score


def filter_news(
    items: list[dict[str, Any]],
    kind: str,
    per_source: int = 10,
    min_score: int = 1,
    limit: int = 80,
    blacklist: list[str] | None = None,
    boost_keywords: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Xəbərləri mövzuya görə süzür, mənbə limiti qoyur və tarixə görə sıralayır.

    `blacklist` sözü başlıqda keçən xəbərlər dərhal atılır; `boost_keywords`
    başlıqda keçənlərə +10 bal əlavə edir.
    """
    blocked = [str(w).strip().lower() for w in (blacklist or []) if str(w).strip()]
    boosted = [str(w).strip().lower() for w in (boost_keywords or []) if str(w).strip()]
    kept: list[dict[str, Any]] = []
    per_source_count: dict[str, int] = {}
    for raw in items:
        item = dict(raw)
        title = str(item.get("title") or "")
        title_low = clean(title).lower()
        if blocked and any(_word_match(word, title_low) for word in blocked):
            continue
        score = score_news(title, kind)
        if boosted and any(_word_match(word, title_low) for word in boosted):
            score = min(100, score + 10)
        if score < max(1, int(min_score)):
            continue
        source = str(item.get("source") or "")
        if per_source_count.get(source, 0) >= per_source:
            continue
        per_source_count[source] = per_source_count.get(source, 0) + 1
        item["score"] = max(int(item.get("score") or 0), score)
        kept.append(item)
    kept.sort(key=lambda row: int(row.get("published_ts") or 0), reverse=True)
    return kept[: max(1, int(limit))]
