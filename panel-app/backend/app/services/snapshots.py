"""Elanların oflayn nüsxələri — mənbədən silinsə də drawer-də oxunur."""

from __future__ import annotations

import html as _html
import json
import re
import urllib.request
from datetime import datetime
from typing import Any

from ..db.connection import state_connection
from . import items as items_service

MAX_TEXT = 6000
FETCH_TIMEOUT = 6
UA = "Mozilla/5.0 (compatible; SexsiKomekciPanel/2.1; personal offline copy)"


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def extract_text(body: str) -> str:
    raw = str(body or "")
    raw = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    meta = ""
    match = re.search(
        r'(?is)<meta[^>]+(?:name|property)=["\'](?:description|og:description)["\'][^>]+content=["\']([^"\']+)',
        raw,
    )
    if match:
        meta = match.group(1)
    text = re.sub(r"(?s)<[^>]+>", " ", raw)
    text = _html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if meta:
        meta_clean = re.sub(r"\s+", " ", _html.unescape(meta)).strip()
        if meta_clean and meta_clean not in text[:500]:
            text = meta_clean + " — " + text
    return text[:MAX_TEXT]


def fetch_page_text(url: str) -> str:
    if not str(url or "").startswith(("http://", "https://")):
        return ""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "az,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=FETCH_TIMEOUT) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        body = response.read(600_000).decode(charset, "replace")
    return extract_text(body)


def _row_payload(row: Any) -> dict[str, Any]:
    try:
        item = json.loads(row["snapshot_json"])
    except (TypeError, ValueError):
        item = {}
    return {
        "uid": str(row["uid"]),
        "title": str(row["title"]),
        "kind": str(row["kind"]),
        "company": str(row["company"]),
        "source": str(row["source"]),
        "url": str(row["url"]),
        "deadline": str(row["deadline"]),
        "content_text": str(row["content_text"]),
        "content_source": str(row["content_source"]),
        "item": item if isinstance(item, dict) else {},
        "fetched_at": str(row["fetched_at"]),
        "updated_at": str(row["updated_at"]),
    }


def get_snapshot(uid: str) -> dict[str, Any] | None:
    with state_connection() as conn:
        row = conn.execute("SELECT * FROM item_snapshots WHERE uid = ?", (str(uid),)).fetchone()
    return _row_payload(row) if row else None


def save_snapshot(
    uid: str, fetch_content: bool = True, refresh: bool = False
) -> dict[str, Any] | None:
    existing = get_snapshot(uid)
    if existing and existing["content_text"] and not refresh:
        return existing
    item = items_service.get_item(uid)
    if item is None:
        return existing
    content = str(item.get("description") or "").strip()
    content_source = "metadata" if content else ""
    if fetch_content and not content:
        try:
            fetched = fetch_page_text(str(item.get("url") or ""))
            if fetched:
                content = fetched
                content_source = "page"
        except Exception:  # noqa: BLE001 - şəbəkə xətası snapshot-u dayandırmır
            content_source = ""
    stamp = _now()
    fetched_at = existing["fetched_at"] if existing else stamp
    payload = json.dumps(item, ensure_ascii=False)
    with state_connection() as conn:
        conn.execute(
            "INSERT INTO item_snapshots "
            "(uid, title, kind, company, source, url, deadline, content_text, content_source, "
            "snapshot_json, fetched_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(uid) DO UPDATE SET title=excluded.title, kind=excluded.kind, "
            "company=excluded.company, source=excluded.source, url=excluded.url, "
            "deadline=excluded.deadline, content_text=excluded.content_text, "
            "content_source=excluded.content_source, snapshot_json=excluded.snapshot_json, "
            "updated_at=excluded.updated_at",
            (
                str(uid),
                str(item.get("title") or ""),
                str(item.get("kind") or ""),
                str(item.get("company") or ""),
                str(item.get("source") or ""),
                str(item.get("url") or ""),
                str(item.get("deadline") or ""),
                content,
                content_source,
                payload,
                fetched_at,
                stamp,
            ),
        )
        conn.commit()
    return get_snapshot(uid)


def list_snapshots(limit: int = 100) -> list[dict[str, Any]]:
    with state_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM item_snapshots ORDER BY updated_at DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
    return [_row_payload(row) for row in rows]


def snapshot_summary() -> dict[str, Any]:
    with state_connection() as conn:
        count = int(conn.execute("SELECT COUNT(*) FROM item_snapshots").fetchone()[0])
    return {"total": count}
