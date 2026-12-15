# -*- coding: utf-8 -*-
"""Telegram bildirisi: xulase + fayl gonderme.

    python tools/notify_telegram.py            # xulase
    python tools/notify_telegram.py --test     # test
    python tools/notify_telegram.py --send-panel  # Panel.html faylini gonder
    python tools/notify_telegram.py --whoami   # chat_id tap
"""
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

import make_site
from common import load_config

ROOT_DIR = os.environ.get("PANEL_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, "data")
LIVE_PATH = os.path.join(DATA_DIR, "live.json")
TG_PATH = os.path.join(DATA_DIR, "telegram.json")
LAST_PATH = os.path.join(DATA_DIR, "tg_last.json")
CFG_PATH = os.path.join(DATA_DIR, "notify_config.json")
SECTIONS = ("jobs_az", "jobs_remote", "news_az", "news_tech", "learning", "places")
MATCH_FIELDS = ("title", "company", "tags", "location", "source", "kind")

MANUAL = """
Telegram qurasdirilmasi:
  Is masasinda "3-TELEGRAM-QURASDIR.bat" faylina iki defe klikleyin.
  (token sorushur, botu yoxlayir, chat_id-ni ozu tapir, test gonderir)
"""


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except Exception:
        return default


def api(token, method, params=None):
    url = "https://api.telegram.org/bot%s/%s" % (token, method)
    data = urllib.parse.urlencode(params or {}).encode("utf-8")
    req = urllib.request.Request(url, data=data)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return {"ok": False, "description": "HTTP %s" % e.code}
    except Exception as e:
        return {"ok": False, "description": type(e).__name__}


def esc(text):
    return (str(text or "").replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def get_keywords():
    """Açar sözlər: env TELEGRAM_KEYWORDS və ya data/notify_config.json."""
    raw = os.environ.get("TELEGRAM_KEYWORDS", "").strip()
    if not raw:
        cfg = load_json(CFG_PATH, {}) or {}
        kws = cfg.get("keywords") if isinstance(cfg, dict) else None
        if isinstance(kws, list):
            return [str(k).strip() for k in kws if str(k).strip()]
        if isinstance(kws, str):
            raw = kws
    if not raw:
        return []
    return [k.strip() for k in raw.split(",") if k.strip()]


EXCLUDED_SOURCES = {"Tap.az"}
EXCLUDED_COMPANIES = {"fərdi işəgötürən", "tap.az işəgötürən"}


def excluded_item(item):
    src = str(item.get("source") or "").strip().lower()
    comp = str(item.get("company") or "").strip().lower()
    title = str(item.get("title") or "").lower()
    if src.startswith("tap.az") or comp in EXCLUDED_COMPANIES:
        return True
    if any(w in title for w in ("axtarıram", "iş axtarıram", "işə ehtiyac")):
        return True
    return False


def matches_keywords(item, keywords):
    if excluded_item(item):
        return False
    if not keywords:
        return True
    blob = " ".join(str(item.get(field) or "") for field in MATCH_FIELDS).lower()
    for keyword in keywords:
        needle = keyword.strip().lower()
        if not needle:
            continue
        if len(needle) <= 3:
            pattern = r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(needle)
            if re.search(pattern, blob):
                return True
        elif needle in blob:
            return True
    return False


def count_new_matches(live, keywords):
    if not keywords:
        counts = live.get("counts") or {}
        return sum((v or {}).get("new", 0) for v in counts.values())
    total = 0
    for section in SECTIONS:
        for item in live.get(section) or []:
            if excluded_item(item):
                continue
            if item.get("is_new") and matches_keywords(item, keywords):
                total += 1
    return total


def _sep():
    return chr(0x2500) * 16
def build_digest(live, keywords=None):
    lines = []
    city = live.get("city") or "-"
    counts = live.get("counts") or {}
    total = sum((v or {}).get("total", 0) for v in counts.values())
    new_total = count_new_matches(live, keywords)
    lines.append("<b>SEXSI KOMEKCI PANELI</b>")
    lines.append("%s | %s" % (esc(city), esc(live.get("generated_at", "-"))))
    lines.append("Baza: <b>%d</b> elan | YENI: <b>%d</b>" % (total, new_total))
    if keywords:
        lines.append("Filtr: <i>%s</i>" % esc(", ".join(keywords)))

    def block(title, rows, n, sub_key):
        rows = [
            x for x in (rows or [])
            if not excluded_item(x) and matches_keywords(x, keywords or [])
        ]
        if not rows:
            return
        picked = [x for x in rows if x.get("is_new")][:n]
        if len(picked) < min(4, n):
            for x in rows:
                if x not in picked:
                    picked.append(x)
                if len(picked) >= n:
                    break
        lines.append("")
        lines.append(_sep())
        lines.append("<b>%s</b>" % title)
        for i, x in enumerate(picked, 1):
            url = x.get("url") or x.get("link") or ""
            ttl = esc((x.get("title") or "")[:100])
            sub = esc(x.get(sub_key) or "") if sub_key else ""
            src = esc(x.get("source") or "")
            bits = " - ".join([b for b in (sub, src) if b])
            tail = (" <i>(" + bits + ")</i>") if bits else ""
            mark = "NEW " if x.get("is_new") else ""
            lines.append('%d. %s<a href="%s">%s</a>%s' % (i, mark, esc(url), ttl, tail))

    block("IS - AZ", live.get("jobs_az"), 5, "company")
    block("REMOTE IS", live.get("jobs_remote"), 4, "company")
    block("XEBER - AZ", live.get("news_az"), 4, None)
    block("TEXNO", live.get("news_tech"), 3, None)
    block("OYRENME", live.get("learning"), 2, "company")
    out, size = [], 0
    for ln in lines:
        if size + len(ln) + 1 > 3300:
            break
        out.append(ln)
        size += len(ln) + 1
    out.append("")
    out.append(_sep())
    out.append('Panel: <a href="http://127.0.0.1:8765/">127.0.0.1:8765</a>')
    return chr(10).join(out)


def send_document(token, chat_id, path, caption=""):
    import mimetypes
    import uuid
    if not os.path.exists(path):
        return {"ok": False, "description": "fayl yoxdur"}
    boundary = "----panel" + uuid.uuid4().hex
    data = open(path, "rb").read()
    chunks = []
    for k, v in (("chat_id", chat_id), ("caption", caption[:900]),
                 ("parse_mode", "HTML")):
        part = ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                % (boundary, k, v))
        chunks.append(part.encode("utf-8"))
    fname = os.path.basename(path)
    ctype = mimetypes.guess_type(fname)[0] or "application/octet-stream"
    head = ("--%s\r\nContent-Disposition: form-data; name=\"document\"; "
            "filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (boundary, fname, ctype))
    chunks.append(head.encode("utf-8"))
    chunks.append(data)
    chunks.append(("\r\n--%s--\r\n" % boundary).encode("utf-8"))
    body = b"".join(chunks)
    req = urllib.request.Request(
        "https://api.telegram.org/bot%s/sendDocument" % token, data=body,
        headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return {"ok": False, "description": "HTTP %s" % e.code}
    except Exception as e:
        return {"ok": False, "description": str(e)[:120]}

def main():
    tg = load_json(TG_PATH, {}) or {}
    token = str(os.environ.get("TELEGRAM_TOKEN") or tg.get("token", "") or "").strip()
    chat_id = str(os.environ.get("TELEGRAM_CHAT_ID") or tg.get("chat_id", "") or "").strip()
    args = [a.lower() for a in sys.argv[1:]]

    if "--dry-run" in args:
        live = load_json(LIVE_PATH, None)
        if live is None:
            print("live.json yoxdur - fetch_all.py isledin")
            return 1
        print(build_digest(live, get_keywords() or None))
        return 0

    if not token:
        print("Telegram qurulmayib - mesaj gonderilmedi.")
        print(MANUAL)
        return 0

    if "--whoami" in args:
        res = api(token, "getUpdates")
        if not res.get("ok"):
            print("Xeta:", res.get("description"))
            return 1
        found = []
        for upd in res.get("result", []):
            msg = upd.get("message") or {}
            chat = msg.get("chat") or {}
            if chat.get("id"):
                found.append((chat["id"], chat.get("first_name") or chat.get("title") or ""))
        for cid, name in found[-5:]:
            print("chat_id = %s   (%s)" % (cid, name))
        if not found:
            print("Mesaj tapilmadi - botunuza 'start' yazin.")
        return 0

    if not chat_id:
        print("chat_id bosdur -> 3-TELEGRAM-QURASDIR.bat isledin")
        return 0

    if "--send-panel" in args:
        pth = os.path.join(ROOT_DIR, "Panel.html")
        cap = ("<b>Panel (oflayn versiya)</b>\n"
               "iPhone: fayli endirin -> Fayllar -> fayla toxunun -> Safari ile acin")
        if "--with-personal" not in args:
            try:
                cfg = load_config()
                with open(pth, encoding="utf-8") as f:
                    html = f.read()
                clean = make_site.build_public_html(
                    html, cfg.get("public_excluded_sources") or [],
                    "Azərbaycan", use_db_counts=False,
                    exclude_kinds=cfg.get("public_exclude_kinds") or [])
                pth = os.path.join(tempfile.gettempdir(), "Panel-public.html")
                with open(pth, "w", encoding="utf-8") as f:
                    f.write(clean)
                cap = ("<b>Panel (ictimai versiya)</b>\n"
                       "Şəxsi ulduz/oxunmuş/status və şəhər məlumatı çıxarılıb.")
            except Exception as e:
                print("Sanitize xetasi:", e)
                return 1
        res = send_document(token, chat_id, pth, cap)
        if res.get("ok"):
            print("OK -> Panel.html Telegram-a gonderildi")
            return 0
        print("Xeta:", res.get("description"))
        return 1

    live = load_json(LIVE_PATH, None)
    if live is None:
        print("live.json yoxdur - fetch_all.py isledin")
        return 1

    keywords = get_keywords()

    if "--test" in args:
        text = ("<b>Test mesaji</b>\nPanel isleyir. Son yenilenme: %s"
                % esc(live.get("generated_at", "-")))
    else:
        today = datetime.now().strftime("%Y-%m-%d")
        last = load_json(LAST_PATH, {}) or {}
        daily_due = last.get("date") != today
        new_total = count_new_matches(live, keywords)
        if keywords:
            # Açar söz filtri aktivdirsə: yalnız uyğun YENİ elan olanda göndər
            if new_total == 0 and "--force" not in args:
                print("Açar sözlərə uyğun yeni elan yoxdur.")
                return 0
        else:
            if new_total == 0 and not daily_due and "--force" not in args:
                print("Yeni elan yoxdur, gunluk xulase artiq gonderilib.")
                return 0
        text = build_digest(live, keywords or None)
        if new_total == 0 and not keywords:
            text = "<b>Gundelik xulase</b> (yeni elan yoxdur)\n\n" + text

    res = api(token, "sendMessage", {
        "chat_id": chat_id, "text": text, "parse_mode": "HTML",
        "disable_web_page_preview": "true"})
    if res.get("ok"):
        try:
            with open(LAST_PATH, "w", encoding="utf-8") as f:
                json.dump({"date": datetime.now().strftime("%Y-%m-%d"),
                           "at": datetime.now().strftime("%Y-%m-%d %H:%M")}, f)
        except Exception:
            pass
        print("OK -> Telegram mesaji gonderildi (%d simvol)" % len(text))
        return 0
    print("Xeta:", res.get("description"))
    return 1


if __name__ == "__main__":
    sys.exit(main())
