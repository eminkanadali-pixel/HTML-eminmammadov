"""Read-only repository for the existing panel DB + new opportunity catalog."""

import json
import os
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OLD_DB = ROOT / "data" / "panel.db"
LIVE = ROOT / "data" / "live.json"
APP_DATA = ROOT / "panel-app" / "data"
OPPORTUNITIES = APP_DATA / "opportunities.json"
OPPORTUNITIES_DIR = APP_DATA / "opportunities"


def state_db():
    """App state DB path; PANEL_APP_DB lets tests use an isolated file."""
    override = os.environ.get("PANEL_APP_DB", "").strip()
    return Path(override) if override else APP_DATA / "app.db"


def _connect():
    if not OLD_DB.exists():
        return None
    uri = f"file:{OLD_DB.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def query_items(
    kind="all",
    q="",
    hours=0,
    only_new=False,
    only_star=False,
    only_status=False,
    limit=100,
    offset=0,
):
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
        where.append(
            "(lower(i.title) LIKE ? OR lower(i.company) LIKE ? "
            "OR lower(i.tags) LIKE ? OR lower(i.source) LIKE ?)"
        )
        args.extend([like] * 4)
    if only_new:
        where.append("i.is_new = 1")
    sql = (
        "SELECT i.*, COALESCE(s1.value,'0') AS star, "
        "COALESCE(s2.value,'0') AS is_read FROM items i "
        "LEFT JOIN state s1 ON s1.uid=i.uid AND s1.field='star' "
        "LEFT JOIN state s2 ON s2.uid=i.uid AND s2.field='read' "
    )
    if where:
        sql += "WHERE " + " AND ".join(where) + " "
    sql += "ORDER BY i.published_ts DESC, i.first_seen DESC LIMIT ? OFFSET ?"
    fetch_limit = max(int(limit), 3000) if (only_star or only_status) else int(limit)
    args.extend([fetch_limit, int(offset)])
    try:
        rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()
    state = load_state()
    out = []
    for row in rows:
        st = state.get(str(row.get("uid")), {})
        row["star"] = st.get("star", row.get("star", "0"))
        row["is_read"] = st.get("read", row.get("is_read", "0"))
        row["status"] = st.get("status", "")
        if only_star and row["star"] != "1":
            continue
        if only_status and not row["status"]:
            continue
        out.append(row)
    return out[: int(limit)]


def counts():
    conn = _connect()
    if conn is None:
        return {}
    try:
        out = {}
        for r in conn.execute(
            "SELECT kind, COUNT(*) c, SUM(is_new) nw " "FROM items GROUP BY kind"
        ):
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
            (f"-{int(days)} day",),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def run_history(limit=6):
    conn = _connect()
    if conn is None:
        return []
    try:
        rows = conn.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (int(limit),)).fetchall()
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
    return {
        "database": "ok" if db_ok else "error",
        "generated_at": generated,
        "items": counts(),
        "opportunities": len(filter_opportunities()),
    }


_CATALOG_CACHE: dict[str, tuple[float, list[dict]]] = {}


def clear_catalog_cache() -> None:
    """Testlər və ya əl ilə yeniləmə üçün kataloq keşini təmizləyir."""
    _CATALOG_CACHE.clear()


def _read_catalog_file(path: Path) -> list[dict]:
    """JSON faylını mtime əsaslı keşlə oxuyur (hər sorğuda disk oxunmur)."""
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return []
    cached = _CATALOG_CACHE.get(str(path))
    if cached and cached[0] == mtime:
        return cached[1]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = [row for row in data if isinstance(row, dict)] if isinstance(data, list) else []
    _CATALOG_CACHE[str(path)] = (mtime, rows)
    return rows


def load_opportunities() -> list[dict]:
    files = sorted(OPPORTUNITIES_DIR.glob("*.json")) if OPPORTUNITIES_DIR.exists() else []
    if not files and OPPORTUNITIES.exists():
        files = [OPPORTUNITIES]
    rows: list[dict] = []
    for path in files:
        rows.extend(_read_catalog_file(path))
    return rows


def _deadline(value):
    raw = str(value or "").strip()
    if len(raw) < 10:
        return None
    try:
        return datetime.strptime(raw[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _is_expired(row):
    deadline = _deadline(row.get("deadline"))
    return bool(deadline and deadline < date.today())


def filter_opportunities(
    kind=None,
    q="",
    country="",
    level="",
    funding="",
    language="",
    employment="",
    visa="",
    category="",
    verified=False,
    deadline_days=0,
):
    rows = load_opportunities()
    today = date.today()
    limit_day = today + timedelta(days=int(deadline_days)) if deadline_days else None
    needle = q.lower()
    out = []
    for r in rows:
        if r.get("status", "active") == "archived" or _is_expired(r):
            continue
        if kind and r.get("kind") != kind:
            continue
        if verified and not r.get("verified"):
            continue
        if limit_day:
            deadline = _deadline(r.get("deadline"))
            if not (deadline and today <= deadline <= limit_day):
                continue
        if country and r.get("country") != country:
            continue
        if level and level not in (r.get("levels") or []):
            continue
        if funding and r.get("funding_type") != funding:
            continue
        if language and r.get("language") != language:
            continue
        if employment and r.get("employment_type") != employment:
            continue
        if visa and r.get("visa_sponsorship") != visa:
            continue
        if category and r.get("category") != category:
            continue
        if needle and needle not in json.dumps(r, ensure_ascii=False).lower():
            continue
        out.append(r)
    return sorted(
        out,
        key=lambda r: (
            not r.get("featured", False),
            r.get("country", ""),
            r.get("title", ""),
        ),
    )
    return sorted(
        rows,
        key=lambda r: (
            not r.get("featured", False),
            r.get("country", ""),
            r.get("title", ""),
        ),
    )


def opportunity_health():
    rows = load_opportunities()
    today = date.today()
    soon = today + timedelta(days=7)
    active = archived = expired = expiring = verified = stale = 0
    last_checked = []
    for row in rows:
        if row.get("status", "active") == "archived":
            archived += 1
            continue
        deadline = _deadline(row.get("deadline"))
        if deadline and deadline < today:
            expired += 1
            continue
        active += 1
        if deadline and today <= deadline <= soon:
            expiring += 1
        if row.get("verified"):
            verified += 1
        checked = _deadline(row.get("deadline_checked"))
        if not checked or (today - checked).days > 30:
            stale += 1
        if row.get("last_checked"):
            last_checked.append(str(row["last_checked"]))
    return {
        "total": len(rows),
        "active": active,
        "archived": archived,
        "expired": expired,
        "expiring_soon": expiring,
        "verified": verified,
        "stale": stale,
        "last_checked": min(last_checked) if last_checked else "",
    }


def deadline_report(max_age_days=30):
    """Kataloqda tarix məlumatının təzəliyi hesabatı (uydurma tarix yoxdur)."""
    today = date.today()
    max_age = int(max_age_days)
    stale, expired, missing = [], [], []
    rows = [r for r in load_opportunities() if r.get("status", "active") != "archived"]
    for row in rows:
        checked = _deadline(row.get("deadline_checked"))
        age = (today - checked).days if checked else None
        entry = {
            "id": row.get("id"),
            "title": row.get("title"),
            "kind": row.get("kind"),
            "deadline": row.get("deadline"),
            "deadline_checked": row.get("deadline_checked"),
            "days_since_check": age,
        }
        if age is None or age > max_age:
            stale.append(entry)
        deadline = _deadline(row.get("deadline"))
        if deadline and deadline < today:
            expired.append(entry)
        if not deadline:
            missing.append(entry)
    return {
        "total": len(rows),
        "max_age_days": max_age,
        "stale": stale,
        "expired": expired,
        "missing_iso": missing,
    }


def opportunity_meta():
    rows = load_opportunities()
    return {
        "countries": sorted({r.get("country") for r in rows if r.get("country")}),
        "levels": sorted({x for r in rows for x in (r.get("levels") or [])}),
        "funding": sorted({r.get("funding_type") for r in rows if r.get("funding_type")}),
        "languages": sorted({r.get("language") for r in rows if r.get("language")}),
        "employment": sorted({r.get("employment_type") for r in rows if r.get("employment_type")}),
        "visa": sorted({r.get("visa_sponsorship") for r in rows if r.get("visa_sponsorship")}),
        "categories": sorted({r.get("category") for r in rows if r.get("category")}),
        "kinds": ["job", "education"],
    }


def _state_conn():
    path = state_db()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS state ("
        "uid TEXT NOT NULL, field TEXT NOT NULL, value TEXT, "
        "item_json TEXT, ts TEXT, PRIMARY KEY(uid, field))"
    )
    conn.execute(
        "CREATE TABLE IF NOT EXISTS state_history ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, "
        "field TEXT NOT NULL, value TEXT, item_json TEXT, ts TEXT)"
    )
    conn.commit()
    return conn


def load_state():
    conn = _state_conn()
    try:
        out = {}
        for r in conn.execute("SELECT uid, field, value FROM state"):
            out.setdefault(r["uid"], {})[r["field"]] = r["value"]
        return out
    finally:
        conn.close()


def starred_items():
    conn = _state_conn()
    try:
        rows = conn.execute(
            "SELECT item_json FROM state WHERE field='star' AND value='1' "
            "AND item_json IS NOT NULL AND item_json<>''"
        ).fetchall()
        items = []
        for r in rows:
            try:
                items.append(json.loads(r["item_json"]))
            except Exception:
                continue
        return items
    finally:
        conn.close()


def state_payload():
    return {"state": load_state(), "items": starred_items()}


def set_state(uid, field, value, item=None):
    if not uid or field not in ("star", "read", "status"):
        raise ValueError("uid/field")
    item_json = None
    if field in ("star", "status") and isinstance(item, dict):
        item_json = json.dumps(item, ensure_ascii=False)
    conn = _state_conn()
    try:
        previous = conn.execute(
            "SELECT value FROM state WHERE uid=? AND field=?", (str(uid), field)
        ).fetchone()
        conn.execute(
            "INSERT INTO state (uid, field, value, item_json, ts) VALUES (?,?,?,?,?) "
            "ON CONFLICT(uid, field) DO UPDATE SET value=excluded.value, "
            "item_json=excluded.item_json, ts=excluded.ts",
            (
                str(uid),
                field,
                str(value)[:100],
                item_json,
                datetime.now().strftime("%Y-%m-%d %H:%M"),
            ),
        )
        if field == "status" and (not previous or previous["value"] != str(value)):
            conn.execute(
                "INSERT INTO state_history (uid, field, value, item_json, ts) "
                "VALUES (?,?,?,?,?)",
                (
                    str(uid),
                    field,
                    str(value)[:100],
                    item_json,
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                ),
            )
        conn.commit()
        return True
    finally:
        conn.close()


def status_history(limit=50):
    conn = _state_conn()
    try:
        rows = conn.execute(
            "SELECT id, uid, value, item_json, ts FROM state_history "
            "WHERE field='status' ORDER BY id DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        out = []
        for r in rows:
            item = {}
            try:
                item = json.loads(r["item_json"]) if r["item_json"] else {}
            except Exception:
                item = {}
            out.append(
                {
                    "id": r["id"],
                    "uid": r["uid"],
                    "value": r["value"],
                    "ts": r["ts"],
                    "title": item.get("title", ""),
                    "company": item.get("company", ""),
                    "url": item.get("url", ""),
                }
            )
        return out
    finally:
        conn.close()
