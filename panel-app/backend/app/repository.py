# -*- coding: utf-8 -*-
"""Read-only repository for the existing panel DB + new opportunity catalog."""
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OLD_DB = ROOT / "data" / "panel.db"
LIVE = ROOT / "data" / "live.json"
APP_DATA = ROOT / "panel-app" / "data"
OPPORTUNITIES = APP_DATA / "opportunities.json"
OPPORTUNITIES_DIR = APP_DATA / "opportunities"
STATE = APP_DATA / "state.json"


def _connect():
    if not OLD_DB.exists():
        return None
    uri = "file:%s?mode=ro" % OLD_DB.as_posix()
    conn = sqlite3.connect(uri, uri=True, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def query_items(kind="all", q="", hours=0, only_new=False, only_star=False,
                limit=100, offset=0):
    conn = _connect()
    if conn is None:
        return []
    where, args = [], []
    if kind and kind != "all":
        where.append("i.kind = ?")
        args.append(kind)
    if hours:
        ts = int((datetime.now() - timedelta(hours=hours)).timestamp())
        where.append("(i.published_ts = 0 OR i.published_ts >= ?)")
        args.append(ts)
    if q:
        like = "%" + q.lower() + "%"
        where.append("(lower(i.title) LIKE ? OR lower(i.company) LIKE ? "
                     "OR lower(i.tags) LIKE ? OR lower(i.source) LIKE ?)")
        args.extend([like] * 4)
    if only_new:
        where.append("i.is_new = 1")
    if only_star:
        where.append("COALESCE(s1.value,'0') = '1'")
    sql = ("SELECT i.*, COALESCE(s1.value,'0') AS star, "
           "COALESCE(s2.value,'0') AS is_read FROM items i "
           "LEFT JOIN state s1 ON s1.uid=i.uid AND s1.field='star' "
           "LEFT JOIN state s2 ON s2.uid=i.uid AND s2.field='read' ")
    if where:
        sql += "WHERE " + " AND ".join(where) + " "
    sql += "ORDER BY i.published_ts DESC, i.first_seen DESC LIMIT ? OFFSET ?"
    args.extend([int(limit), int(offset)])
    try:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


def counts():
    conn = _connect()
    if conn is None:
        return {}
    try:
        out = {}
        for r in conn.execute("SELECT kind, COUNT(*) c, SUM(is_new) nw "
                              "FROM items GROUP BY kind"):
            out[r["kind"]] = {"total": r["c"], "new": r["nw"] or 0}
        return out
    finally:
        conn.close()


def stats(days=14):
    conn = _connect()
    if conn is None:
        return []
    try:
        rows = conn.execute(
            "SELECT date(first_seen) d, kind, COUNT(*) c FROM items "
            "WHERE date(first_seen) >= date('now', ?) GROUP BY d, kind ORDER BY d",
            ("-%d day" % int(days),)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def health():
    conn = _connect()
    db_ok = False
    if conn is not None:
        try:
            conn.execute("SELECT 1").fetchone()
            db_ok = True
        except Exception:
            db_ok = False
        finally:
            conn.close()
    generated = ""
    if LIVE.exists():
        try:
            generated = json.loads(LIVE.read_text(encoding="utf-8")).get("generated_at", "")
        except Exception:
            pass
    return {"database": "ok" if db_ok else "error",
            "generated_at": generated,
            "items": counts(),
            "opportunities": len(load_opportunities())}


def load_opportunities():
    rows = []
    files = []
    if OPPORTUNITIES_DIR.exists():
        files = sorted(OPPORTUNITIES_DIR.glob("*.json"))
    if not files and OPPORTUNITIES.exists():
        files = [OPPORTUNITIES]
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                rows.extend(data)
        except Exception:
            continue
    return rows


def filter_opportunities(kind=None, q="", country="", level="", funding=""):
    rows = load_opportunities()
    if kind:
        rows = [r for r in rows if r.get("kind") == kind]
    if q:
        needle = q.lower()
        rows = [r for r in rows if needle in json.dumps(r, ensure_ascii=False).lower()]
    if country:
        rows = [r for r in rows if r.get("country") == country]
    if level:
        rows = [r for r in rows if level in (r.get("levels") or [])]
    if funding:
        rows = [r for r in rows if r.get("funding_type") == funding]
    return sorted(rows, key=lambda r: (not r.get("featured", False),
                                       r.get("country", ""), r.get("title", "")))


def opportunity_meta():
    rows = load_opportunities()
    return {
        "countries": sorted({r.get("country") for r in rows if r.get("country")}),
        "levels": sorted({x for r in rows for x in (r.get("levels") or [])}),
        "funding": sorted({r.get("funding_type") for r in rows if r.get("funding_type")}),
        "kinds": ["job", "education"],
    }


def load_state():
    if not STATE.exists():
        return {}
    try:
        data = json.loads(STATE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def set_state(uid, field, value):
    if not uid or field not in ("star", "read", "status"):
        raise ValueError("uid/field")
    data = load_state()
    item = data.setdefault(str(uid), {})
    item[str(field)] = str(value)[:100]
    APP_DATA.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE)
    return True
