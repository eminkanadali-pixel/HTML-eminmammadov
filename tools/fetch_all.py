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
from sources import fetch_all_sources  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
