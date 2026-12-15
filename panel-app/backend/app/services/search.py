"""Ağıllı axtarış servisi — başlıq/şirkət/teq/təsvir üzrə çəkili sıralama."""

from __future__ import annotations

import re
from typing import Any

from . import items as items_service


def _tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-zəğıöşüç0-9+#.]+", (text or "").lower()) if len(w) >= 2]


def rank_rows(rows: list[dict[str, Any]], q: str, limit: int = 30) -> list[dict[str, Any]]:
    query_tokens = _tokens(q)
    if not query_tokens:
        return []
    phrase = " ".join(query_tokens)
    scored: list[tuple[int, int, dict[str, Any]]] = []
    for row in rows:
        title = str(row.get("title") or "").lower()
        company = str(row.get("company") or "").lower()
        tags = str(row.get("tags") or "").lower()
        desc = str(row.get("description") or "").lower()
        source = str(row.get("source") or "").lower()
        score = 0
        matched = 0
        for token in query_tokens:
            hit = False
            if token in title:
                score += 18
                hit = True
                if title.startswith(token):
                    score += 6
            if token in tags:
                score += 10
                hit = True
            if token in company:
                score += 9
                hit = True
            if token in source:
                score += 5
                hit = True
            if token in desc:
                score += 6
                hit = True
            if hit:
                matched += 1
        if matched == 0:
            continue
        # bütün sözlər uyğundursa əlavə bal
        if matched == len(query_tokens):
            score += 12
        if phrase in title:
            score += 20
        if int(row.get("is_new") or 0):
            score += 3
        item = dict(row)
        item["search_score"] = score
        scored.append((score, int(row.get("published_ts") or 0), item))
    scored.sort(key=lambda entry: (entry[0], entry[1]), reverse=True)
    return [item for _, _, item in scored[: max(1, int(limit))]]


def search(q: str, kind: str = "all", limit: int = 30) -> dict[str, Any]:
    text = str(q or "").strip()
    if not text:
        return {"query": "", "total": 0, "items": []}
    rows = items_service.query_items(kind=kind or "all", limit=1000)
    ranked = rank_rows(rows, text, limit=limit)
    return {"query": text, "kind": kind or "all", "total": len(ranked), "items": ranked}
