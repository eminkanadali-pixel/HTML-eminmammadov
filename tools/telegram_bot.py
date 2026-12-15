# -*- coding: utf-8 -*-
"""Telegram bot əmrləri (mövcud mesajları növbə ilə emal edir).

    python tools/telegram_bot.py

Əmrlər: /latest, /search <söz>, /deadlines, /digest, /keywords, /help.
Hər işə salınmada `getUpdates` oxunur, cavablar göndərilir, offset saxlanılır.
Yalnız `telegram.json`/env-dəki chat_id-yə cavab verir.
"""
import json
import os
import sqlite3
import sys
from datetime import date

from notify_deadlines import due_items, format_deadline, load_opportunities
from notify_telegram import (
    LIVE_PATH,
    ROOT_DIR,
    TG_PATH,
    api,
    build_digest,
    esc,
    get_keywords,
    load_json,
)

STATE_PATH = os.path.join(ROOT_DIR, "data", "tg_bot_state.json")
DB_PATH = os.path.join(ROOT_DIR, "data", "panel.db")
MAX_LEN = 3800


def send(token, chat_id, text):
    return api(
        token,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": text[:MAX_LEN],
            "parse_mode": "HTML",
            "disable_web_page_preview": "true",
        },
    )


def item_line(row, with_kind=False):
    title = esc((row.get("title") or "")[:110])
    url = row.get("url") or ""
    meta = " · ".join(
        part
        for part in (row.get("company") or row.get("source") or "", str(row.get("published") or "")[:10])
        if part
    )
    kind = "[%s] " % esc(row.get("kind")) if with_kind and row.get("kind") else ""
    tail = " <i>(%s)</i>" % esc(meta) if meta else ""
    return '• %s<a href="%s">%s</a>%s' % (kind, esc(url), title, tail)


def cmd_latest(db, limit=10):
    rows = db.execute(
        "SELECT title,url,company,source,kind,published FROM items "
        "WHERE COALESCE(hidden,0)=0 AND COALESCE(closed,0)=0 "
        "AND source NOT LIKE 'Tap.az%' "
        "AND lower(COALESCE(company,'')) NOT IN ('fərdi işəgötürən','tap.az işəgötürən') "
        "ORDER BY first_seen DESC, published_ts DESC LIMIT ?",
        (limit,),
    ).fetchall()
    if not rows:
        return "Hələ elan yoxdur."
    lines = ["<b>🆕 Son əlavə olunanlar</b>", ""]
    lines += [item_line(dict(row), True) for row in rows]
    return "\n".join(lines)


def cmd_search(db, query, limit=8):
    q = (query or "").strip()
    if not q:
        return "İstifadə: <code>/search python</code>"
    like = "%%%s%%" % q
    rows = db.execute(
        "SELECT title,url,company,source,kind,published FROM items "
        "WHERE (title LIKE ? OR company LIKE ? OR tags LIKE ? OR source LIKE ?) "
        "AND COALESCE(hidden,0)=0 AND COALESCE(closed,0)=0 "
        "AND source NOT LIKE 'Tap.az%' "
        "AND lower(COALESCE(company,'')) NOT IN ('fərdi işəgötürən','tap.az işəgötürən') "
        "ORDER BY published_ts DESC, first_seen DESC LIMIT ?",
        (like, like, like, like, limit),
    ).fetchall()
    if not rows:
        return "“%s” üzrə nəticə tapılmadı." % esc(q)
    lines = ["<b>🔎 Axtarış: %s</b>" % esc(q), ""]
    lines += [item_line(dict(row), True) for row in rows]
    return "\n".join(lines)


def cmd_deadlines(days=30):
    due = due_items(load_opportunities(), date.today(), days)
    if not due:
        return "Yaxın 30 gündə deadline yoxdur."
    lines = ["<b>⏳ Yaxın deadline-lər (30 gün)</b>", ""]
    for left, deadline, row in due[:12]:
        url = row.get("official_url") or ""
        title = esc(row.get("title", ""))
        left_text = "bu gün" if left == 0 else "%d gün qalıb" % left
        lines.append(
            '• <a href="%s">%s</a> — %s (%s)' % (esc(url), title, format_deadline(deadline), left_text)
        )
    return "\n".join(lines)


def cmd_keywords():
    keywords = get_keywords()
    if not keywords:
        return "Açar söz filtri yoxdur — bütün yeniliklər göndərilir."
    return "<b>🔑 Bildiriş açar sözləri</b>\n" + ", ".join(esc(k) for k in keywords)


def cmd_digest():
    live = load_json(LIVE_PATH, None)
    if not live:
        return "Məlumat yoxdur — hələ yenilənmə işləməyib."
    return build_digest(live, get_keywords() or None)


def cmd_help():
    return (
        "<b>Əmrlər</b>\n"
        "/latest — son əlavə olunan elanlar\n"
        "/search &lt;söz&gt; — elanlarda axtarış\n"
        "/deadlines — yaxın deadline-lər (30 gün)\n"
        "/digest — qısa xülasə\n"
        "/keywords — aktiv açar sözlər\n"
        "/help — bu kömək"
    )


def handle(db, text):
    raw = (text or "").strip()
    if not raw:
        return None
    if not raw.startswith("/"):
        return "Salam! 👋 Axtarış üçün <code>/search söz</code> yaz.\n\n" + cmd_help()
    parts = raw.split(maxsplit=1)
    command = parts[0].lower().split("@")[0]
    arg = parts[1].strip() if len(parts) > 1 else ""
    if command in ("/start", "/help"):
        return cmd_help()
    if command == "/latest":
        return cmd_latest(db)
    if command == "/search":
        return cmd_search(db, arg)
    if command == "/deadlines":
        return cmd_deadlines()
    if command == "/keywords":
        return cmd_keywords()
    if command == "/digest":
        return cmd_digest()
    return "Əmr tanınmadı.\n\n" + cmd_help()


def save_state(offset):
    try:
        os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
        with open(STATE_PATH, "w", encoding="utf-8") as handle_file:
            json.dump({"offset": offset}, handle_file)
    except OSError:
        pass


def main():
    tg = load_json(TG_PATH, {}) or {}
    token = str(os.environ.get("TELEGRAM_TOKEN") or tg.get("token", "") or "").strip()
    allowed_chat = str(os.environ.get("TELEGRAM_CHAT_ID") or tg.get("chat_id", "") or "").strip()
    if not token:
        print("Telegram qurulmayıb.")
        return 0

    state = load_json(STATE_PATH, {}) or {}
    offset = int(state.get("offset") or 0)
    result = api(
        token,
        "getUpdates",
        {
            "offset": offset,
            "timeout": 0,
            "allowed_updates": json.dumps(["message"]),
        },
    )
    if not result.get("ok"):
        print("getUpdates xətası:", result.get("description"))
        return 1

    updates = result.get("result") or []
    if not updates:
        save_state(offset)
        print("Yeni mesaj yoxdur.")
        return 0

    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    replied = 0
    try:
        for update in updates:
            offset = max(offset, int(update.get("update_id") or 0) + 1)
            message = update.get("message") or {}
            chat_id = str((message.get("chat") or {}).get("id") or "")
            if allowed_chat and chat_id != allowed_chat:
                continue
            reply = handle(db, message.get("text") or "")
            if not reply:
                continue
            sent = send(token, chat_id, reply)
            if sent.get("ok"):
                replied += 1
            else:
                print("sendMessage xətası:", sent.get("description"))
    finally:
        db.close()
    save_state(offset)
    # Emal olunmuş mesajları Telegram tərəfində təsdiqlə (digər pollerlərin təkrarı olmasın)
    try:
        api(
            token,
            "getUpdates",
            {"offset": offset, "timeout": 0, "allowed_updates": json.dumps(["message"])},
        )
    except Exception:  # noqa: BLE001
        pass
    print("Bot: %d cavab göndərildi (offset=%d)" % (replied, offset))
    return 0


if __name__ == "__main__":
    sys.exit(main())
