# -*- coding: utf-8 -*-
import json
import unittest

import _helpers  # noqa: F401
import make_site


class PublicBuildTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = {
            "generated_at": "2026-12-13 09:00",
            "city": "Tərtər",
            "counts": {"news_az": {"total": 10, "new": 2},
                       "jobs_az": {"total": 5, "new": 1}},
            "stats": [{"d": "2026-12-13", "kind": "news_az", "c": 1}],
            "runs": [{"id": 1}],
            "errors": ["daxili xeta"],
            "news_az": [
                {"uid": "1", "kind": "news_az", "title": "A", "source": "Report.az",
                 "star": "1", "is_read": "1", "status": "cv", "score": 3,
                 "source_url": "https://report.az/"},
                {"uid": "2", "kind": "news_az", "title": "B", "source": "Google News",
                 "star": "0", "is_read": "0", "score": 1},
            ],
            "jobs_az": [
                {"uid": "3", "kind": "jobs_az", "title": "C", "source": "jobsearch.az",
                 "star": "0", "is_read": "0", "score": 2},
            ],
            "jobs_remote": [], "news_tech": [], "learning": [], "places": [],
            "total_shown": 3,
        }
        self.html = ("<html><body><script>\nconst EMBEDDED = "
                     + json.dumps(self.snapshot, ensure_ascii=False)
                     + ";\n</script></body></html>")

    def test_extract_and_replace(self):
        snap = make_site.extract_snapshot(self.html)
        self.assertEqual(snap["city"], "Tərtər")
        out = make_site.replace_snapshot(self.html, snap)
        self.assertEqual(make_site.extract_snapshot(out)["city"], "Tərtər")

    def test_sanitize_strips_personal_and_excluded(self):
        clean = make_site.sanitize_snapshot(
            self.snapshot, ["Google News", "jobsearch.az"], "Azərbaycan",
            counts={"news_az": {"total": 9, "new": 1}})
        self.assertEqual(clean["city"], "Azərbaycan")
        self.assertEqual(clean["build"], "public")
        self.assertNotIn("runs", clean)
        self.assertNotIn("errors", clean)
        self.assertEqual(clean["counts"]["news_az"]["total"], 9)
        self.assertEqual(len(clean["news_az"]), 1)
        self.assertEqual(clean["jobs_az"], [])
        item = clean["news_az"][0]
        for field in ("star", "is_read", "status"):
            self.assertNotIn(field, item)
        self.assertEqual(item["score"], 0)
        self.assertEqual(clean["total_shown"], 1)

    def test_exclude_kinds(self):
        clean = make_site.sanitize_snapshot(
            self.snapshot, [], "Azərbaycan",
            counts={"places": {"total": 3, "new": 0},
                    "news_az": {"total": 1, "new": 1}},
            exclude_kinds=["places"])
        self.assertEqual(clean["places"], [])
        self.assertNotIn("places", clean["counts"])
        self.assertEqual(clean["news_az"][0]["title"], "A")

    def test_build_public_html_has_no_personal_data(self):
        out = make_site.build_public_html(
            self.html, ["Google News", "jobsearch.az"], "Azərbaycan",
            use_db_counts=False)
        self.assertNotIn("Tərtər", out)
        self.assertNotIn('"is_read"', out)
        self.assertNotIn('"star"', out)
        self.assertNotIn('"status"', out)
        self.assertNotIn("jobsearch.az", out)
        self.assertIn('"build": "public"', out)
        snap = make_site.extract_snapshot(out)
        self.assertEqual(snap["city"], "Azərbaycan")
        self.assertEqual(snap["total_shown"], 1)


if __name__ == "__main__":
    unittest.main()
