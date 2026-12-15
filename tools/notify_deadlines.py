# -*- coding: utf-8 -*-
"""Yaxınlaşan deadline-lər üçün Telegram bildirişi.

    python tools/notify_deadlines.py            # 7 gün içində bitənləri göndər
    python tools/notify_deadlines.py --dry-run  # göndərmədən çap et
    python tools/notify_deadlines.py --days 30  # pəncərəni dəyiş

Eyni deadline bir dəfə bildirilir (`data/tg_deadlines.json`).
Token/chat: env (TELEGRAM_TOKEN, TELEGRAM_CHAT_ID) və ya `data/telegram.json`.
"""
import argparse
import glob
import json
import os
import sqlite3
import sys
from datetime import date, datetime

from notify_telegram import api, esc, load_json

ROOT_DIR = os.environ.get("PANEL_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
TG_PATH = os.path.join(DATA_DIR, "telegram.json")
STATE_PATH = os.path.join(DATA_DIR, "tg_deadlines.json")
OPP_DIR = os.path.join(ROOT_DIR, "panel-app", "data", "opportunities")

AZ_MONTHS = [
    "yanvar",
    "fevral",
    "mart",
    "aprel",
    "may",
    "iyun",
    "iyul",
    "avqust",
    "sentyabr",
    "oktyabr",
    "noyabr",
    "dekabr",
]


def load_opportunities():
    rows = []
    for path in sorted(glob.glob(os.path.join(OPP_DIR, "*.json"))):
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            continue
        if isinstance(data, list):
            rows.extend(row for row in data if isinstance(row, dict))
    return rows


def load_job_deadlines():
    """panel.db-də son tarixi olan elanları (vakansiyalar) oxuyur."""
    db_path = os.path.join(DATA_DIR, "panel.db")
    if not os.path.exists(db_path):
        return []
    rows = []
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            for row in conn.execute(
                "SELECT uid, title, company, source, deadline, url FROM items "
                "WHERE COALESCE(deadline,'') <> '' AND kind LIKE 'jobs%' "
                "AND COALESCE(hidden,0)=0 AND COALESCE(closed,0)=0 "
                "AND source NOT LIKE 'Tap.az%' "
                "AND lower(COALESCE(company,'')) NOT IN ('fərdi işəgötürən','tap.az işəgötürən')"
            ):
                rows.append({
                    "id": "job:" + str(row["uid"]),
                    "title": row["title"],
                    "organization": row["company"] or row["source"] or "",
                    "official_url": row["url"] or "",
                    "deadline": row["deadline"],
                })
        finally:
            conn.close()
    except Exception:
        return []
    return rows


def parse_deadline(value):
    raw = str(value or "").strip()
    if len(raw) < 10:
        return None
    try:
        return datetime.strptime(raw[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def format_deadline(day: date) -> str:
    return f"{day.day} {AZ_MONTHS[day.month - 1]} {day.year}"


def due_items(rows, today, days):
    out = []
    for row in rows:
        if row.get("status", "active") == "archived":
            continue
        deadline = parse_deadline(row.get("deadline"))
        if not deadline:
            continue
        left = (deadline - today).days
        if 0 <= left <= days:
            out.append((left, deadline, row))
    return sorted(out, key=lambda item: (item[0], str(item[2].get("title", ""))))


def build_message(items):
    lines = ["<b>⏳ Yaxınlaşan deadline-lər</b>", ""]
    for left, deadline, row in items:
        url = row.get("official_url") or row.get("source_url") or ""
        title = esc(str(row.get("title", ""))[:120])
        org = esc(str(row.get("organization", ""))[:60])
        when = format_deadline(deadline)
        left_text = "bu gün" if left == 0 else f"{left} gün qalıb"
        tail = f" — <i>{org}</i>" if org else ""
        lines.append(f'• <a href="{esc(url)}">{title}</a>{tail}\n  {when} ({left_text})')
    lines.append("")
    lines.append("Panel: xaricdə təhsil / iş bölməsi")
    return "\n".join(lines)


MILESTONES = (7, 2, 1)


def milestone_for(left):
    for milestone in sorted(MILESTONES):
        if left <= milestone:
            return milestone
    return None


def main():
    parser = argparse.ArgumentParser(description="Deadline Telegram bildirişi")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    today = date.today()
    rows = load_opportunities() + load_job_deadlines()
    due = due_items(rows, today, max(0, args.days))
    if not due:
        print("Yaxınlaşan deadline yoxdur.")
        return 0

    state = load_json(STATE_PATH, {}) or {}
    notified = state.get("notified") if isinstance(state.get("notified"), dict) else {}
    fresh = []
    fresh_marks = []
    for entry in due:
        left, deadline, row = entry
        milestone = milestone_for(left)
        if milestone is None:
            continue
        key = str(row.get("id") or row.get("official_url") or row.get("title") or "")
        mark = "%s@%d" % (key, milestone)
        if notified.get(mark) == deadline.isoformat():
            continue
        fresh.append(entry)
        fresh_marks.append((mark, deadline))
    if not fresh:
        print("Yeni deadline bildirişi yoxdur (7/2/1 gün hamısı göndərilib).")
        return 0

    text = build_message(fresh)
    if args.dry_run:
        print(text)
        return 0

    tg = load_json(TG_PATH, {}) or {}
    token = str(os.environ.get("TELEGRAM_TOKEN") or tg.get("token", "") or "").strip()
    chat_id = str(os.environ.get("TELEGRAM_CHAT_ID") or tg.get("chat_id", "") or "").strip()
    if not token or not chat_id:
        print("Telegram qurulmayıb - mesaj göndərilmədi.")
        return 0

    result = api(
        token,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": "true",
        },
    )
    if not result.get("ok"):
        print("Xəta:", result.get("description"))
        return 1

    for mark, deadline in fresh_marks:
        notified[mark] = deadline.isoformat()
    keep = {}
    for key, value in notified.items():
        day = parse_deadline(value)
        if day and (day - today).days >= -1:
            keep[key] = value
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(STATE_PATH, "w", encoding="utf-8") as handle:
            json.dump({"notified": keep, "updated": today.isoformat()}, handle, ensure_ascii=False)
    except OSError:
        pass
    print(f"OK -> {len(fresh)} deadline Telegram-a göndərildi")
    return 0


if __name__ == "__main__":
    sys.exit(main())
