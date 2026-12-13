# -*- coding: utf-8 -*-
"""
Telegram sehrbazi (interaktiv): token sorushur, yoxlayir, bot linkini verir,
mesajinizi gozleyir, chat_id-ni tapib yazir ve test mesaji gonderir.

    python tools/tg_wizard.py
    (ve ya Is masasindaki "Telegram-Qurasdir.bat")
"""
import json
import os
import sys
import time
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
    try:
        with open(TG_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save(cfg):
    os.makedirs(os.path.dirname(TG_PATH), exist_ok=True)
    with open(TG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def find_chats(token):
    ups = api(token, "getUpdates", {"limit": 100})
    if not ups.get("ok"):
        return []
    chats = {}
    for upd in ups.get("result", []):
        msg = upd.get("message") or upd.get("edited_message") or {}
        chat = msg.get("chat") or {}
        if chat.get("id"):
            chats[str(chat["id"])] = chat.get("first_name") or chat.get("title") or "?"
    return list(chats.items())


LINK_HINT = """
!!! BU TOKEN DEYIL - BOT LINKIDIR !!!

  "https://t.me/xeberbotu_bot"  ve ya  "@xeberbotu_bot"
      -> bu botun UNVANIDIR (link). Token yerine yaramaz.

  TOKEN ise BotFather-in verdiyi UZUN setirdir, boyle gorunur:
      8321946571:AAHk3LmN9pQrS7tUvWxYz1aB2cD3eF4gH5

  Tokeni buradan alin:
      Telegram -> @BotFather -> /mybots -> botunuzu secin -> "API Token"
"""


def problem_of(value):
    """Daxil edilenin token olmadigini tez anlamaq ucun yoxlama."""
    v = (value or "").strip()
    low = v.lower()
    if "t.me/" in low or low.startswith("@"):
        return "link"
    if " " in v:
        return "space"
    if ":" not in v:
        return "colon"
    return None


def acquire_token(initial=""):
    """Tokeni sorushur, yoxlayir; duzgun deyilse yeniden sorushur (3 cehd)."""
    token = (initial or "").strip().strip('"').strip("'")
    for attempt in range(1, 4):
        if not token:
            print("\nTelegram -> @BotFather -> /mybots -> botunuz -> API Token")
            print("Token bu formada olur:  8321946571:AAHk3LmN9...")
            try:
                token = input("\nTokeni buraya yapisdirin ve Enter basin:\n> ")
                token = token.strip().strip('"').strip("'")
            except EOFError:
                print("Token daxil edilmedi.")
                return None, None

        if not token:
            return None, None

        prob = problem_of(token)
        if prob == "link":
            print(LINK_HINT)
            token = ""
            continue
        if prob == "space":
            print("\nDIQQET: tokende bosluq var (kocurme zamanı yaranib). Yeniden yapisdirin.")
            token = ""
            continue
        if prob == "colon":
            print("\nDIQQET: tokende ':' isaresi yoxdur - bu token deyil.")
            print("Token iki hisseden ibaretdir:  8321946571:AAHk...")
            token = ""
            continue

        me = api(token, "getMe")
        if me.get("ok"):
            return token, me["result"]

        desc = str(me.get("description", ""))
        print("\nXETA: token qebul edilmedi ->", desc)
        if "not found" in desc.lower() or "unauthorized" in desc.lower():
            print("  Bu token movcud deyil. Sebeb: sehv kocurulme, ya da token 'Revoke' edilib.")
            print("  BotFather -> /mybots -> botunuz -> API Token (yenisini kocurun).")
        token = ""
    return None, None


def main():
    cfg = load()
    token = str(cfg.get("token", "") or "").strip()
    chat_id = str(cfg.get("chat_id", "") or "").strip()

    if len(sys.argv) > 2 and sys.argv[1] == "--token":
        token = sys.argv[2].strip()

    print("=" * 58)
    print(" TELEGRAM QURASDIRMA SEHRBAZI")
    print("=" * 58)

    if not token:
        print("\nTelegram -> @BotFather -> /mybots -> botunuz -> API Token")
        print("Token bu formada olur:  8321946571:AAHk3LmN9...")
        try:
            token = input("\nTokeni buraya yapisdirin ve Enter basin:\n> ")
        except EOFError:
            print("Token daxil edilmedi.")
            return 1

    token, bot = acquire_token(token)
    if not token or not bot:
        print("\nQurasdirma tamamlanmadi - yeniden cehd edin (Telegram-Qurasdir.bat).")
        return 1

    username = bot.get("username", "")
    print("\nBot tapildi : @%s  (%s)" % (username, bot.get("first_name", "")))
    print("Telegram link: https://t.me/%s" % username)

    cfg["token"] = token
    save(cfg)
    print("Token yadda saxlanildi -> data/telegram.json")

    chats = find_chats(token)
    if not chats and not chat_id:
        print("\n" + "-" * 58)
        print("INDI TELEFONDA (ve ya telegram web-de):")
        print("  1) Bu linki acin : https://t.me/%s" % username)
        print("  2) 'START' / 'BASLAT' duymesine basin")
        print("  3) Botun penceresine bir soz yazin (mes. 'salam')")
        print("-" * 58)
        print("\n95 saniye gozleyirem... (Ctrl+C ile cixmaq olar)")
        limit = time.time() + 95
        while time.time() < limit:
            chats = find_chats(token)
            if chats:
                break
            time.sleep(3)
            print("  ... gozleyirem", end="\r", flush=True)

    if not chats:
        print("\n\nHele mesaj gelmedi. Botunuza 'start' yazib yeniden cehd edin:")
        print("  python tools/tg_setup.py")
        return 2

    cid, name = chats[-1]
    cfg["chat_id"] = cid
    save(cfg)
    print("\nchat_id tapildi: %s  (%s) -> yadda saxlanildi" % (cid, name))

    test = api(token, "sendMessage", {
        "chat_id": cid,
        "text": ("✅ <b>Qurasdirma tamamlandi!</b>\n\n"
                 "Sexsi Komekci Paneli her yenilemede (09:00 ve 19:00) bura xulase gonderecek."),
        "parse_mode": "HTML",
    })
    if test.get("ok"):
        print("\nOK -> Test mesaji gonderildi. Telegrami yoxlayin!")
        print("\nArtıq heç nə etmək lazım deyil. Yoxlamaq üçün:")
        print("  python tools\\notify_telegram.py")
        return 0
    print("Test mesaji gonderilmedi:", test.get("description"))
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nDayandirildi.")
        sys.exit(130)
