# -*- coding: utf-8 -*-
"""Panel.html -> deploy/index.html (ictimai versiya).

Şəxsi vəziyyət (ulduz, oxunmuş, status), şəhər və şəxsi uyğunluq balı
çıxarılır. `public_excluded_sources` siyahısındakı mənbələr filterlənir.
"""
import json
import os
import re
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

from common import load_config  # noqa: E402
from db import DB  # noqa: E402

ROOT = os.path.dirname(TOOLS)
PANEL = os.path.join(ROOT, "Panel.html")
OUT = os.path.join(ROOT, "deploy", "index.html")

ITEM_KINDS = ("news_az", "news_tech", "jobs_az", "jobs_remote", "learning", "places")
PERSONAL_FIELDS = ("star", "is_read", "status")
SNAPSHOT_RE = re.compile(r"const EMBEDDED = (\{.*?\});\s*</script>", re.S)


def extract_snapshot(html):
    m = SNAPSHOT_RE.search(html)
    if not m:
        raise ValueError("EMBEDDED snapshot tapilmadi")
    return json.loads(m.group(1))


def clean_item(it):
    if not isinstance(it, dict):
        return it
    out = dict(it)
    for field in PERSONAL_FIELDS:
        out.pop(field, None)
    out["score"] = 0  # ictimai versiyada şəxsi uyğunluq balı göstərilmir
    return out


def sanitize_snapshot(snapshot, excluded_sources=None, city_label="Azərbaycan",
                      counts=None, exclude_kinds=None):
    data = json.loads(json.dumps(snapshot, ensure_ascii=False))
    excluded = {s for s in (excluded_sources or []) if s}
    for kind in ITEM_KINDS:
        rows = data.get(kind)
        if isinstance(rows, list):
            data[kind] = [
                clean_item(x) for x in rows
                if not isinstance(x, dict) or x.get("source") not in excluded
            ]
    for kind in (exclude_kinds or []):
        if kind in ITEM_KINDS:
            data[kind] = []
    data["city"] = city_label
    data.pop("runs", None)
    data.pop("errors", None)
    if counts is not None:
        data["counts"] = dict(counts)
    if isinstance(data.get("counts"), dict):
        for kind in (exclude_kinds or []):
            data["counts"].pop(kind, None)
    data["total_shown"] = sum(len(data.get(k) or []) for k in ITEM_KINDS)
    data["build"] = "public"
    return data


def replace_snapshot(html, snapshot):
    payload = json.dumps(snapshot, ensure_ascii=False).replace("</", "<\\/")
    m = SNAPSHOT_RE.search(html)
    if not m:
        raise ValueError("EMBEDDED snapshot tapilmadi")
    return html[:m.start()] + "const EMBEDDED = " + payload + ";\n</script>" + html[m.end():]


def public_counts(excluded_sources):
    try:
        db = DB().init()
        try:
            return db.counts(excluded_sources)
        finally:
            db.close()
    except Exception:
        return None


def build_public_html(html, excluded_sources=None, city_label="Azərbaycan",
                      counts=None, use_db_counts=True, exclude_kinds=None):
    snapshot = extract_snapshot(html)
    if counts is None and use_db_counts:
        counts = public_counts(excluded_sources)
    clean = sanitize_snapshot(snapshot, excluded_sources, city_label, counts,
                              exclude_kinds=exclude_kinds)
    return replace_snapshot(html, clean)


def main():
    cfg = load_config()
    excluded = cfg.get("public_excluded_sources") or []
    exclude_kinds = cfg.get("public_exclude_kinds") or []
    city = str(cfg.get("public_city_label") or "Azərbaycan")

    if not os.path.exists(PANEL):
        print("XETA: Panel.html tapilmadi. Əvvəl make_dashboard.py işlədin.")
        return 1
    with open(PANEL, encoding="utf-8") as f:
        html = f.read()

    out = build_public_html(html, excluded, city, exclude_kinds=exclude_kinds)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)

    data = extract_snapshot(out)
    counts = data.get("counts") or {}
    print("OK ->", OUT)
    print("  seher etiketi :", data.get("city"))
    print("  gosterilen    :", data.get("total_shown"))
    print("  xaric edilen  :", ", ".join(excluded) or "yoxdur")
    print("  xaric bolmeler:", ", ".join(exclude_kinds) or "yoxdur")
    print("  bolmeler      :", ", ".join(
        "%s=%d" % (k, (counts.get(k) or {}).get("total", 0)) for k in ITEM_KINDS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
