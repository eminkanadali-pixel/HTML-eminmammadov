"""CI-only seed database for Playwright E2E tests. Never used in production."""

import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "panel.db"

conn = sqlite3.connect(DB)
conn.executescript("""
CREATE TABLE IF NOT EXISTS items (
  uid TEXT PRIMARY KEY, kind TEXT NOT NULL, title TEXT NOT NULL, url TEXT,
  source TEXT, company TEXT, location TEXT, salary TEXT, tags TEXT,
  published TEXT, published_ts INTEGER DEFAULT 0, first_seen TEXT,
  last_seen TEXT, image TEXT DEFAULT '', source_url TEXT DEFAULT '',
  score INTEGER DEFAULT 0, is_new INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS state (
  uid TEXT NOT NULL, field TEXT NOT NULL, value TEXT, ts TEXT,
  PRIMARY KEY (uid, field)
);
CREATE TABLE IF NOT EXISTS runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, started TEXT, finished TEXT,
  added INTEGER DEFAULT 0, total INTEGER DEFAULT 0, errors TEXT
);
""")
now = datetime.now().strftime("%Y-%m-%d %H:%M")
ts = int(time.time())
kinds = ["jobs_az", "jobs_remote", "news_az", "news_tech", "learning", "places"]
conn.execute("DELETE FROM items")
conn.execute("DELETE FROM runs")
for i in range(1, 141):
    kind = kinds[i % len(kinds)]
    conn.execute(
        "INSERT OR REPLACE INTO items (uid,kind,title,url,source,company,location,"
        "salary,tags,published,published_ts,first_seen,last_seen,score,is_new,source_url) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            f"ci-{i:03d}",
            kind,
            f"CI Item {i:03d}",
            f"https://example.com/item/{i}",
            "CI Source",
            "CI Company",
            "Baku",
            "",
            "test",
            now,
            ts - (i * 60),
            now,
            now,
            i % 5,
            1,
            "https://example.com/",
        ),
    )
conn.execute(
    "INSERT INTO runs (started, finished, added, total, errors) VALUES (?,?,?,?,?)",
    (now, now, 140, 140, ""),
)
conn.commit()
conn.close()
(DATA / "live.json").write_text(
    json.dumps(
        {
            "generated_at": now,
            "city": "Baku",
            "counts": {},
        },
        ensure_ascii=False,
    ),
    encoding="utf-8",
)
print("seeded", DB)
