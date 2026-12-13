# -*- coding: utf-8 -*-
import unittest
from unittest import mock

import _helpers
import sources
from _helpers import fixture


class ParserTests(unittest.TestCase):
    def test_parse_rss(self):
        rows = sources.parse_rss(fixture("rss.xml"), "news_az", "RemoteOK")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "Yeni texnologiya layihəsi")
        self.assertGreater(rows[0]["published_ts"], 0)
        self.assertEqual(rows[0]["source_url"], "https://remoteok.com/")
        self.assertEqual(rows[0]["image"], "https://example.com/i.jpg")
        self.assertIn("example.com/news/1", rows[0]["url"])

    def test_parse_remoteok(self):
        rows = sources.parse_remoteok(fixture("remoteok.json"), "jobs_remote", "RemoteOK")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Senior Python Developer")
        self.assertEqual(rows[0]["company"], "Acme")
        self.assertIn("$60K", rows[0]["salary"])
        self.assertEqual(rows[0]["source_url"], "https://remoteok.com/")

    def test_parse_arbeitnow(self):
        rows = sources.parse_arbeitnow(fixture("arbeitnow.json"), "jobs_remote", "Arbeitnow")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["location"], "Remote")
        self.assertEqual(rows[1]["location"], "Munich")

    def test_parse_remotive(self):
        rows = sources.parse_remotive(fixture("remotive.json"), "jobs_remote", "Remotive")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Backend Developer")
        self.assertEqual(rows[0]["location"], "Worldwide")
        self.assertEqual(rows[0]["source_url"], "https://remotive.com/")

    def test_parse_jobicy(self):
        rows = sources.parse_jobicy(fixture("jobicy.json"), "jobs_remote", "Jobicy")
        self.assertEqual(len(rows), 1)
        self.assertIn("70000", rows[0]["salary"])
        self.assertIn("DevOps", rows[0]["tags"])

    def test_parse_hn(self):
        rows = sources.parse_hn(fixture("hn.json"), "news_tech", "Hacker News")
        self.assertEqual(len(rows), 2)
        self.assertIn("id=2", rows[1]["url"])

    def test_parse_jobsearch(self):
        rows = sources.parse_jobsearch(fixture("jobsearch.html"), "jobs_az", "jobsearch.az")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "Python Developer")
        self.assertTrue(rows[0]["url"].startswith("https://www.jobsearch.az/vacancies/"))

    def test_is_tech(self):
        self.assertTrue(sources.is_tech("Süni intellekt layihəsi"))
        self.assertTrue(sources.is_tech("yeni mobil telefon"))
        self.assertFalse(sources.is_tech("Hava haqqında məlumat"))


class FetchPlanTests(unittest.TestCase):
    def _run(self, enabled):
        urls = []

        def fake_get(url, timeout=25, headers=None):
            urls.append(url)
            return ""

        cfg = {"enable_google_news": enabled,
               "news_queries_az": ["texnologiya"],
               "remotive_min_hours": 0}
        with mock.patch("sources.http_get", side_effect=fake_get), \
                mock.patch("sources.robots_allowed", return_value=True), \
                mock.patch("sources.mark_fetched"), \
                mock.patch("sources.is_due", return_value=True), \
                mock.patch("sources.load_catalogs", return_value=[]):
            items, errors = sources.fetch_all_sources(timeout=1,
                                                      log=lambda *a: None,
                                                      cfg=cfg)
        self.assertEqual(items, [])
        self.assertIsInstance(errors, list)
        return urls

    def test_google_news_disabled(self):
        urls = self._run(False)
        self.assertFalse(any("news.google.com" in u for u in urls))
        self.assertTrue(any("jobsearch.az" in u for u in urls))

    def test_google_news_enabled_when_opted_in(self):
        urls = self._run(True)
        self.assertTrue(any("news.google.com" in u for u in urls))


if __name__ == "__main__":
    unittest.main()
