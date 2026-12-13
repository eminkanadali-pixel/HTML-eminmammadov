# -*- coding: utf-8 -*-
"""Telegram konfiqurasiyasini maskelenmis gosterir (token sizmir)."""
import json
import os

P = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                 "data", "telegram.json")
cfg = json.load(open(P, encoding="utf-8"))
t = str(cfg.get("token", "") or "")
c = str(cfg.get("chat_id", "") or "")
print("token   :", (t[:10] + "..." + t[-4:]) if len(t) > 16 else ("BOS" if not t else "QISA"))
print("token uz:", len(t), "| ':' var:", ":" in t)
print("chat_id :", c if c else "BOS")
print("veziyyet :", "HAZIR" if (t and c) else "QURULMAYIB")
