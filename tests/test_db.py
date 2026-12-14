# -*- coding: utf-8 -*-
import os
import tempfile
import unittest

import _helpers  # noqa: F401
import common
import db


class DBTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.td.name, "test.db")
        self.db = db.DB(self.path).init()
        self.now = int(common.datetime.now().timestamp())
        self.a = {"kind": "news_az", "title": "A", "url": "https://a/1",
                  "source": "S1", "source_url": "https://s1/",
                  "score": 1, "published_ts": self.now}
        self.b = {"kind": "jobs_az", "title": "B", "url": "https://b/1",
                  "source": "S2", "source_url": "https://s2/",
                  "score": 2, "published_ts": self.now}
        self.a["uid"] = common.make_uid("news_az", self.a["url"])
        self.b["uid"] = common.make_uid("jobs_az", self.b["url"])

    def tearDown(self):
        self.db.close()
        self.td.cleanup()

    def test_upsert_source_url_and_counts(self):
        added, updated = self.db.upsert_many([self.a, self.b])
        self.assertEqual((added, updated), (2, 0))
        rows = {r["title"]: r for r in self.db.query()}
        self.assertEqual(rows["A"]["source_url"], "https://s1/")
        self.assertEqual(rows["B"]["source_url"], "https://s2/")
        counts = self.db.counts()
        self.assertEqual(counts["news_az"]["total"], 1)
        self.assertEqual(counts["news_az"]["new"], 1)
        self.assertEqual(counts["jobs_az"]["new"], 1)

    def test_is_new_reset_only_present_kinds(self):
        self.db.upsert_many([self.a, self.b])
        self.db.upsert_many([self.a])
        counts = self.db.counts()
        self.assertEqual(counts["news_az"]["new"], 0)
        self.assertEqual(counts["jobs_az"]["new"], 1)

    def test_counts_exclude_sources(self):
        self.db.upsert_many([self.a, self.b])
        counts = self.db.counts(exclude_sources=["S1"])
        self.assertNotIn("news_az", counts)
        self.assertEqual(counts["jobs_az"]["total"], 1)

    def test_prune_uses_last_seen_and_keeps_star(self):
        self.db.upsert_many([self.a, self.b])
        self.db.conn.execute("UPDATE items SET last_seen='2020-01-01 00:00'")
        self.db.conn.commit()
        self.db.set_state(self.a["uid"], "star", "1")
        removed = self.db.prune(days=1)
        self.assertEqual(removed, 1)
        titles = [r["title"] for r in self.db.query()]
        self.assertEqual(titles, ["A"])

    def test_purge_sources(self):
        self.db.upsert_many([self.a, self.b])
        removed = self.db.purge_sources(["S2"])
        self.assertEqual(removed, 1)
        self.assertEqual([r["title"] for r in self.db.query()], ["A"])

    def test_prune_old_age_limits(self):
        old_job = {"kind": "jobs_az", "title": "Old job", "url": "https://old/job",
                   "source": "S", "published_ts": self.now - 100 * 86400}
        old_job["uid"] = common.make_uid("jobs_az", old_job["url"])
        fresh_job = {"kind": "jobs_az", "title": "Fresh job", "url": "https://new/job",
                     "source": "S", "published_ts": self.now - 10 * 86400}
        fresh_job["uid"] = common.make_uid("jobs_az", fresh_job["url"])
        old_news = {"kind": "news_az", "title": "Old news", "url": "https://old/news",
                    "source": "S", "published_ts": self.now - 200 * 86400}
        old_news["uid"] = common.make_uid("news_az", old_news["url"])
        self.db.upsert_many([old_job, fresh_job, old_news])
        # Ulduz olsa belə köhnə elan silinir
        self.db.set_state(old_job["uid"], "star", "1")
        removed = self.db.prune_old(job_max_age_days=90, content_max_age_days=180)
        self.assertEqual(removed, 2)
        self.assertEqual([r["title"] for r in self.db.query()], ["Fresh job"])

    def test_prune_old_undated_by_first_seen(self):
        item = {"kind": "jobs_az", "title": "No date", "url": "https://nd/1",
                "source": "S", "published_ts": 0}
        item["uid"] = common.make_uid("jobs_az", item["url"])
        self.db.upsert_many([item])
        self.db.conn.execute("UPDATE items SET first_seen='2020-01-01 00:00'")
        self.db.conn.commit()
        self.assertEqual(self.db.prune_old(90, 180), 1)

    def test_state_roundtrip(self):
        self.db.upsert_many([self.a])
        self.db.set_state(self.a["uid"], "read", "1")
        row = [r for r in self.db.query() if r["uid"] == self.a["uid"]][0]
        self.assertEqual(row["is_read"], "1")
        self.assertEqual(row["star"], "0")


if __name__ == "__main__":
    unittest.main()
