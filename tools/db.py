# -*- coding: utf-8 -*-
"""
SQLite verilenler bazasi qati.
Butun elanlar/xeberler burada saxlanilir: arxiv, oxunmus/ulduz veziyyeti, statistika.

    from db import DB
    db = DB(); db.init(); db.upsert_many(items)
"""
import os
import sqlite3
import sys
from datetime import datetime, timedelta

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
from common import make_uid, now_iso  # noqa: E402

ROOT = os.environ.get("PANEL_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(ROOT, "data", "panel.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    uid          TEXT PRIMARY KEY,
    kind         TEXT NOT NULL,
    title        TEXT NOT NULL,
    url          TEXT,
    source       TEXT,
    company      TEXT,
    location     TEXT,
    salary       TEXT,
    tags         TEXT,
    published    TEXT,
    published_ts INTEGER DEFAULT 0,
    first_seen   TEXT,
    last_seen    TEXT,
    image        TEXT DEFAULT '',
    source_url   TEXT DEFAULT '',
    description  TEXT DEFAULT '',
    contact      TEXT DEFAULT '',
    company_url  TEXT DEFAULT '',
    deadline     TEXT DEFAULT '',
    employment_type TEXT DEFAULT '',
    score        INTEGER DEFAULT 0,
    is_new       INTEGER DEFAULT 1
);
CREATE INDEX IF NOT EXISTS idx_source ON items(source);
CREATE INDEX IF NOT EXISTS idx_kind_pub ON items(kind, published_ts DESC);
CREATE INDEX IF NOT EXISTS idx_pub ON items(published_ts DESC);

CREATE TABLE IF NOT EXISTS state (
    uid   TEXT NOT NULL,
    field TEXT NOT NULL,
    value TEXT,
    ts    TEXT,
    PRIMARY KEY (uid, field)
);

CREATE TABLE IF NOT EXISTS runs (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    started  TEXT,
    finished TEXT,
    added    INTEGER DEFAULT 0,
    total    INTEGER DEFAULT 0,
    errors   TEXT
);
"""


class DB:
    def __init__(self, path=DB_PATH):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.conn = sqlite3.connect(path, timeout=20)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")

    def init(self):
        self.conn.executescript(SCHEMA)
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(items)").fetchall()]
        extra_cols = (
            ("image", "TEXT DEFAULT ''"),
            ("source_url", "TEXT DEFAULT ''"),
            ("description", "TEXT DEFAULT ''"),
            ("contact", "TEXT DEFAULT ''"),
            ("company_url", "TEXT DEFAULT ''"),
            ("deadline", "TEXT DEFAULT ''"),
            ("employment_type", "TEXT DEFAULT ''"),
            ("hidden", "INTEGER DEFAULT 0"),
            ("archive_source", "TEXT DEFAULT ''"),
            ("closed", "INTEGER DEFAULT 0"),
            ("closed_at", "TEXT DEFAULT ''"),
        )
        for name, ddl in extra_cols:
            if name not in cols:
                self.conn.execute("ALTER TABLE items ADD COLUMN %s %s" % (name, ddl))
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_source ON items(source)")
        try:
            self.conn.execute(
                "CREATE VIRTUAL TABLE IF NOT EXISTS items_fts USING fts5("
                "uid UNINDEXED, title, company, tags, description, source, "
                "tokenize='unicode61')"
            )
            item_count = self.conn.execute("SELECT COUNT(*) FROM items").fetchone()[0]
            fts_count = self.conn.execute("SELECT COUNT(*) FROM items_fts").fetchone()[0]
            if item_count and not fts_count:
                self.conn.execute(
                    "INSERT INTO items_fts(uid,title,company,tags,description,source) "
                    "SELECT uid, COALESCE(title,''), COALESCE(company,''), COALESCE(tags,''), "
                    "COALESCE(description,''), COALESCE(source,'') FROM items"
                )
            self.conn.execute(
                "CREATE TRIGGER IF NOT EXISTS items_fts_ai AFTER INSERT ON items BEGIN "
                "INSERT INTO items_fts(uid,title,company,tags,description,source) VALUES "
                "(new.uid, COALESCE(new.title,''), COALESCE(new.company,''), "
                "COALESCE(new.tags,''), COALESCE(new.description,''), COALESCE(new.source,'')); END"
            )
            self.conn.execute(
                "CREATE TRIGGER IF NOT EXISTS items_fts_ad AFTER DELETE ON items BEGIN "
                "DELETE FROM items_fts WHERE uid = old.uid; END"
            )
            self.conn.execute(
                "CREATE TRIGGER IF NOT EXISTS items_fts_au AFTER UPDATE OF "
                "title, company, tags, description, source ON items BEGIN "
                "DELETE FROM items_fts WHERE uid = old.uid; "
                "INSERT INTO items_fts(uid,title,company,tags,description,source) VALUES "
                "(new.uid, COALESCE(new.title,''), COALESCE(new.company,''), "
                "COALESCE(new.tags,''), COALESCE(new.description,''), COALESCE(new.source,'')); END"
            )
        except sqlite3.OperationalError:
            pass
        self.conn.commit()
        return self

    # ---------- yazma ----------
    def upsert_many(self, items):
        """Yeni elanlari elave edir. Qaytarir: (elave_edildi, yenilendi)."""
        added = updated = 0
        now = now_iso()
        # yalnız bu çekilişdə iştirak edən kind-lər üçün "YENI" nişanını sıfırla
        kinds = sorted({str(it.get("kind", "")) for it in items if it.get("kind")})
        if kinds:
            marks = ",".join("?" * len(kinds))
            self.conn.execute("UPDATE items SET is_new=0 WHERE kind IN (%s)" % marks, kinds)
        for it in items:
            uid = it.get("uid") or make_uid(it.get("kind", ""), it.get("url"))
            row = self.conn.execute("SELECT uid FROM items WHERE uid=?", (uid,)).fetchone()
            if row:
                self.conn.execute(
                    "UPDATE items SET last_seen=?, score=?, salary=COALESCE(NULLIF(?,''),salary),"
                    " location=COALESCE(NULLIF(?,''),location), tags=COALESCE(NULLIF(?,''),tags),"
                    " image=COALESCE(NULLIF(?,''),image), source_url=COALESCE(NULLIF(?,''),source_url),"
                    " company=COALESCE(NULLIF(?,''),company), description=COALESCE(NULLIF(?,''),description),"
                    " contact=COALESCE(NULLIF(?,''),contact), company_url=COALESCE(NULLIF(?,''),company_url),"
                    " deadline=COALESCE(NULLIF(?,''),deadline),"
                    " employment_type=COALESCE(NULLIF(?,''),employment_type),"
                    " closed=0, closed_at=''"
                    " WHERE uid=?",
                    (now, it.get("score", 0), it.get("salary", ""), it.get("location", ""),
                     it.get("tags", ""), (it.get("image") or ""),
                     (it.get("source_url") or ""), (it.get("company") or ""),
                     (it.get("description") or "")[:4000], (it.get("contact") or ""),
                     (it.get("company_url") or ""), (it.get("deadline") or ""),
                     (it.get("employment_type") or ""), uid))
                updated += 1
            else:
                self.conn.execute(
                    "INSERT INTO items (uid,kind,title,url,source,company,location,salary,tags,"
                    "published,published_ts,first_seen,last_seen,score,image,source_url,"
                    "description,contact,company_url,deadline,employment_type)"
                    " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (uid, it.get("kind", ""), it.get("title", ""), it.get("url", ""),
                     it.get("source", ""), it.get("company", ""), it.get("location", ""),
                     it.get("salary", ""), it.get("tags", ""), it.get("published", ""),
                     int(it.get("published_ts") or 0), now, now, int(it.get("score") or 0),
                     (it.get("image") or ""), (it.get("source_url") or ""),
                     (it.get("description") or "")[:4000], (it.get("contact") or ""),
                     (it.get("company_url") or ""), (it.get("deadline") or ""),
                     (it.get("employment_type") or "")))
                added += 1
        self.conn.commit()
        return added, updated

    def set_state(self, uid, field, value):
        self.conn.execute(
            "INSERT INTO state (uid, field, value, ts) VALUES (?,?,?,?)"
            " ON CONFLICT(uid, field) DO UPDATE SET value=excluded.value, ts=excluded.ts",
            (uid, field, str(value), now_iso()))
        self.conn.commit()

    def log_run(self, started, finished, added, total, errors):
        self.conn.execute(
            "INSERT INTO runs (started, finished, added, total, errors) VALUES (?,?,?,?,?)",
            (started, finished, added, total, "; ".join(errors or [])[:500]))
        self.conn.commit()

    def prune(self, days=60):
        """Uzun müddət görülməyən elanları sil (ulduzlananlar qalır)."""
        cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M")
        cur = self.conn.execute(
            "DELETE FROM items WHERE COALESCE(NULLIF(last_seen,''), first_seen) < ?"
            " AND COALESCE(hidden,0)=0"
            " AND uid NOT IN (SELECT uid FROM state WHERE field='star' AND value='1')",
            (cutoff,))
        self.conn.commit()
        return cur.rowcount

    def prune_old(self, job_max_age_days=90, content_max_age_days=180):
        """Çox köhnə elanları sil (ulduzdan asılı olmayaraq).

        Vakansiyalar `job_max_age_days`, digər məzmun `content_max_age_days`
        gündən köhnədirsə silinir. Tarixsiz (published_ts=0) elanlarda
        `first_seen` nəzərə alınır.
        """
        now = datetime.now()
        job_ts = int((now - timedelta(days=int(job_max_age_days))).timestamp())
        all_ts = int((now - timedelta(days=int(content_max_age_days))).timestamp())
        old_seen = (now - timedelta(days=int(content_max_age_days))).strftime("%Y-%m-%d %H:%M")
        cur1 = self.conn.execute(
            "DELETE FROM items WHERE kind LIKE 'jobs%' AND COALESCE(hidden,0)=0 "
            "AND published_ts > 0 AND published_ts < ?",
            (job_ts,))
        cur2 = self.conn.execute(
            "DELETE FROM items WHERE COALESCE(hidden,0)=0 AND published_ts > 0 AND published_ts < ?",
            (all_ts,))
        cur3 = self.conn.execute(
            "DELETE FROM items WHERE COALESCE(hidden,0)=0 "
            "AND published_ts = 0 AND COALESCE(NULLIF(first_seen,''),'') <> ''"
            " AND first_seen < ?",
            (old_seen,))
        self.conn.commit()
        return (cur1.rowcount or 0) + (cur2.rowcount or 0) + (cur3.rowcount or 0)

    def delete_uids(self, uids):
        """Uid siyahısına uyğun elanları silir (chunk-larla)."""
        clean_uids = [str(u) for u in (uids or []) if u]
        if not clean_uids:
            return 0
        total = 0
        for i in range(0, len(clean_uids), 400):
            chunk = clean_uids[i:i + 400]
            cur = self.conn.execute(
                "DELETE FROM items WHERE uid IN (%s)" % ",".join("?" * len(chunk)), chunk)
            total += cur.rowcount or 0
        self.conn.commit()
        return total

    def purge_sources(self, sources):
        """Siyahıdakı mənbələrin bütün elanlarını bazadan silir."""
        names = [str(s) for s in (sources or []) if s]
        if not names:
            return 0
        cur = self.conn.execute(
            "DELETE FROM items WHERE source IN (%s)" % ",".join("?" * len(names)), names)
        self.conn.commit()
        return cur.rowcount


    # ---------- oxuma ----------
    def query(self, kind=None, q=None, hours=None, only_new=False, only_star=False,
              limit=300, offset=0, only_status=False):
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
            where.append("(lower(i.title) LIKE ? OR lower(i.company) LIKE ?"
                         " OR lower(i.tags) LIKE ? OR lower(i.source) LIKE ?)")
            args.extend([like] * 4)
        if only_new:
            where.append("i.is_new = 1")
        if only_star:
            where.append("COALESCE(s1.value,'0') = '1'")
        if only_status:
            where.append("EXISTS (SELECT 1 FROM state st WHERE st.uid=i.uid AND st.field='status' AND st.value<>'')")

        sql = ("SELECT i.*, COALESCE(s1.value,'0') AS star,"
               " COALESCE(s2.value,'0') AS is_read "
               "FROM items i "
               "LEFT JOIN state s1 ON s1.uid=i.uid AND s1.field='star' "
               "LEFT JOIN state s2 ON s2.uid=i.uid AND s2.field='read' ")
        if where:
            sql += "WHERE " + " AND ".join(where) + " "
        sql += "ORDER BY i.published_ts DESC, i.first_seen DESC LIMIT ? OFFSET ?"
        args.extend([int(limit), int(offset)])
        return [dict(r) for r in self.conn.execute(sql, args).fetchall()]

    def counts(self, exclude_sources=None):
        out = {}
        sql = "SELECT kind, COUNT(*) c, SUM(is_new) nw FROM items"
        args = []
        excluded = [s for s in (exclude_sources or []) if s]
        if excluded:
            sql += " WHERE source NOT IN (%s)" % ",".join("?" * len(excluded))
            args = excluded
        for r in self.conn.execute(sql + " GROUP BY kind", args):
            out[r["kind"]] = {"total": r["c"], "new": r["nw"] or 0}
        return out

    def stats(self, days=14):
        rows = self.conn.execute(
            "SELECT date(first_seen) d, kind, COUNT(*) c FROM items "
            "WHERE date(first_seen) >= date('now', ?) GROUP BY d, kind ORDER BY d",
            ("-%d day" % int(days),)).fetchall()
        return [dict(r) for r in rows]

    def run_history(self, limit=10):
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM runs ORDER BY id DESC LIMIT ?", (int(limit),)).fetchall()]

    def log_source_runs(self, runs):
        """Mənbə yoxlamalarının nəticələrini app.db -> source_runs cədvəlinə yazır."""
        if not runs:
            return 0
        path = os.path.join(ROOT, "panel-app", "data", "app.db")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        conn = sqlite3.connect(path, timeout=10)
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS source_runs ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, "
                "started TEXT NOT NULL, finished TEXT NOT NULL, ok INTEGER NOT NULL DEFAULT 0, "
                "items_found INTEGER NOT NULL DEFAULT 0, items_new INTEGER NOT NULL DEFAULT 0, "
                "http_status INTEGER, error TEXT NOT NULL DEFAULT \'\', "
                "duration_ms INTEGER NOT NULL DEFAULT 0)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_source_runs_source "
                "ON source_runs(source, id DESC)"
            )
            rows = [
                (
                    str(r.get("source") or ""),
                    str(r.get("started") or ""),
                    str(r.get("finished") or ""),
                    1 if r.get("ok") else 0,
                    int(r.get("items_found") or 0),
                    int(r.get("items_new") or 0),
                    r.get("http_status"),
                    str(r.get("error") or "")[:400],
                    int(r.get("duration_ms") or 0),
                )
                for r in runs
            ]
            conn.executemany(
                "INSERT INTO source_runs (source, started, finished, ok, items_found, "
                "items_new, http_status, error, duration_ms) VALUES (?,?,?,?,?,?,?,?,?)",
                rows,
            )
            conn.commit()
            return len(rows)
        finally:
            conn.close()

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass
