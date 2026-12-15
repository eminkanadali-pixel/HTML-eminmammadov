# -*- coding: utf-8 -*-
"""
Butun menbeleri cekir -> SQLite bazasina yazir -> Panel ucun snapshot hazirlayir.

    python tools/fetch_all.py
"""
import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import LEGACY_JOB_SOURCES, load_config  # noqa: E402
from db import DB  # noqa: E402
from news_filter import score_news  # noqa: E402
from sources import fetch_all_sources  # noqa: E402

ROOT = os.environ.get("PANEL_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
LIVE_PATH = os.path.join(DATA, "live.json")

KINDS = ("news_az", "news_tech", "jobs_az", "jobs_remote", "learning", "places")
SNAPSHOT_PER_KIND = 90


def score_job(item, keywords):
    blob = (" " + str(item.get("title", "")) + " " + str(item.get("tags", ""))
            + " " + str(item.get("company", "")) + " ").lower()
    return sum(1 for k in keywords if k and k.lower() in blob)


def main():
    started = datetime.now().strftime("%Y-%m-%d %H:%M")
    t0 = time.time()
    cfg = load_config()
    timeout = int(cfg.get("timeout", 25))
    keywords = cfg.get("job_keywords") or []

    db = DB().init()
    print("Menbeler cekilir...")
    items, errors = fetch_all_sources(timeout=timeout, cfg=cfg)

    for it in items:
        if it["kind"].startswith("jobs"):
            it["score"] = score_job(it, keywords)

    # eyni uid ikinci defe gelmesin
    seen, unique = set(), []
    for it in items:
        if it["uid"] in seen:
            continue
        seen.add(it["uid"])
        unique.append(it)

    added, updated = db.upsert_many(unique)
    purged_boards = db.purge_sources(LEGACY_JOB_SOURCES)
    pruned = db.prune(days=45)
    pruned_old = db.prune_old(
        job_max_age_days=int(cfg.get("job_max_age_days", 90)),
        content_max_age_days=int(cfg.get("content_max_age_days", 180)),
    )
    # Keyfiyyət filtri: bazada qalmış köhnə deyingən/mənasız xəbərləri təmizlə
    news_rows = db.conn.execute(
        "SELECT uid, kind, title FROM items WHERE kind IN ('news_az', 'news_tech')"
    ).fetchall()
    bad_news = [r["uid"] for r in news_rows if score_news(r["title"], r["kind"]) == 0]
    pruned_news = db.delete_uids(bad_news)
    # Kataloq dəyişibsə (learning/places) köhnə uyğunsuz qeydləri sil
    pruned_catalog = 0
    for kind in ("learning", "places"):
        keep = {it["uid"] for it in unique if it.get("kind") == kind}
        if not keep:
            continue
        old = [r["uid"] for r in db.conn.execute(
            "SELECT uid FROM items WHERE kind = ?", (kind,)).fetchall()]
        pruned_catalog += db.delete_uids([u for u in old if u not in keep])

    # snapshot (oflayn panel ucun)
    snapshot = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "city": cfg.get("city", ""),
        "counts": db.counts(),
        "stats": db.stats(14),
        "runs": db.run_history(6),
        "errors": errors,
    }
    total = 0
    for kind in KINDS:
        rows = db.query(kind=kind, limit=SNAPSHOT_PER_KIND)
        snapshot[kind] = rows
        total += len(rows)
    snapshot["total_shown"] = total

    os.makedirs(DATA, exist_ok=True)
    with open(LIVE_PATH, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False)

    finished = datetime.now().strftime("%Y-%m-%d %H:%M")
    db.log_run(started, finished, added, len(unique), errors)

    print("\n=== NETICE ===")
    print("  cekildi        : %d elan" % len(unique))
    print("  yeni           : %d" % added)
    print("  yenilendi      : %d" % updated)
    print("  silindi(kohne) : %d" % max(pruned, 0))
    print("  silindi(yas)   : %d" % max(pruned_old, 0))
    print("  silindi(xeber) : %d" % max(pruned_news, 0))
    if pruned_catalog:
        print("  kataloq yenilendi: %d" % pruned_catalog)
    if purged_boards:
        print("  temizlendi(elan saytlari): %d" % purged_boards)
    print("  baza            : %s" % ", ".join(
        "%s=%d" % (k, v["total"]) for k, v in sorted(db.counts().items())))
    print("  sure           : %.1f san" % (time.time() - t0))
    if errors:
        print("  xetilar (%d)   : %s" % (len(errors), "; ".join(errors[:5])))
    db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
