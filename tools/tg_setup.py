# -*- coding: utf-8 -*-
"""
Telegram qurasdirma komekcisi:
  1) tokeni yoxlayir (getMe)
  2) botun linkini gosterir
  3) sizin mesajinizdan chat_id-ni tapir ve data/telegram.json-a YAZIR
  4) test mesaji gonderir

    python tools/tg_setup.py
"""
import json
import os
import sys
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TG_PATH = os.path.join(ROOT, "data", "telegram.json")


def api(token, method, params=None):
    url = "https://api.telegram.org/bot%s/%s" % (token, method)
    data = urllib.parse.urlencode(params or {}).encode("utf-8")
    req = urllib.request.Request(url, data=data)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return {"ok": False, "description": "HTTP %s" % e.code}
    except Exception as e:
        return {"ok": False, "description": "%s: %s" % (type(e).__name__, e)}


def load():
    if not os.path.exists(TG_PATH):
        return {}
    with open(TG_PATH, encoding="utf-8") as f:
        return json.load(f)


def save(cfg):
    with open(TG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def main():
    cfg = load()
    token = str(cfg.get("token", "") or "").strip().strip('"').strip("'")
    chat_id = str(cfg.get("chat_id", "") or "").strip()

    if not token:
        print("XETA: data/telegram.json faylinda 'token' bosdur.")
        return 1
    if " " in token or len(token) < 20:
        print("DIQQET: token formatı qəribədir (uzunluq %d)." % len(token))
        print("  Dogru format: 123456789:AAH...  (iki hisse, ':' ile)")
    print("Token :", token[:10] + "..." + token[-4:], "(uzunluq %d)" % len(token))

    me = api(token, "getMe")
    if not me.get("ok"):
        print("\nXETA: token qebul edilmedi ->", me.get("description"))
        print("  Sebeb ola biler: token natamam kocurulub, artiq bosluq, ya da bot silinib.")
        print("  @BotFather -> /mybots -> botunuz -> API Token ile yeniden kocurun.")
        return 1

    bot = me["result"]
    username = bot.get("username", "")
    print("Bot   : @%s  (%s)" % (username, bot.get("first_name", "")))
    print("Link  : https://t.me/%s" % username)

    ups = api(token, "getUpdates", {"limit": 100})
    if not ups.get("ok"):
        print("\ngetUpdates xetasi:", ups.get("description"))
        return 1

    chats = {}
    for upd in ups.get("result", []):
        msg = upd.get("message") or upd.get("edited_message") or {}
        chat = msg.get("chat") or {}
        if chat.get("id"):
            chats[str(chat["id"])] = chat.get("first_name") or chat.get("title") or "?"

    if not chats:
        print("\n--- HELE MESAJ TAPILMADI ---")
        print("1) Bu linki acin (telefonda ve ya kompüterde): https://t.me/%s" % username)
        print("2) Asagida 'START' / 'BASLAT' duymesine basin")
        print("3) Botun penceresine her hansi bir soz yazin (mes. 'salam')")
        print("4) Sonra bu komandani tekrar isledin:  python tools/tg_setup.py")
        return 2

    if len(chats) > 1:
        print("\nBir nece chat tapildi:")
        for cid, name in chats.items():
            print("   chat_id = %s   (%s)" % (cid, name))
        print("En son mesaj gonderen secilir.")

    cid = list(chats.keys())[-1]
    name = chats[cid]
    print("\nTapildi: chat_id = %s  (%s)" % (cid, name))

    cfg["token"] = token
    cfg["chat_id"] = cid
    save(cfg)
    print("data/telegram.json yenilendi (chat_id yazildi).")

    test = api(token, "sendMessage", {
        "chat_id": cid,
        "text": "✅ <b>Qurasdirma tamamlandi!</b>\n\nŞəxsi Köməkçi Paneli artıq hər yeniləmədə "
                "(09:00 və 19:00) bura xülasə göndərəcək.",
        "parse_mode": "HTML",
    })
    if test.get("ok"):
        print("OK -> Test mesaji gonderildi. Telegrami yoxlayin!")
        return 0
    print("Test mesaji gonderilmedi:", test.get("description"))
    return 1


if __name__ == "__main__":
    sys.exit(main())
