# -*- coding: utf-8 -*-
"""Xeber tezeliyi hesabati."""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db import DB  # noqa: E402

db = DB().init()
now = datetime.now().timestamp()
for kind in ("news_az", "news_tech", "jobs_remote"):
    rows = db.query(kind=kind, limit=400)
    ages = [((now - r["published_ts"]) / 3600.0) for r in rows if r.get("published_ts")]
    if not ages:
        print("%-12s tarix yoxdur" % kind)
        continue
    ages.sort()
    print("%-12s say=%-4d orta=%.1f saat | en yeni=%.1f saat | en kohne=%.0f saat"
          % (kind, len(rows), sum(ages) / len(ages), ages[0], ages[-1]))
print("\n=== EN TEZE 5 AZ XEBERI ===")
for r in db.query(kind="news_az", limit=5):
    age = (now - r["published_ts"]) / 3600.0 if r.get("published_ts") else -1
    print("  %5.1f saat | %-22s | %s" % (age, (r["source"] or "")[:22], (r["title"] or "")[:62]))
db.close()
