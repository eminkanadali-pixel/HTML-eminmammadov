# -*- coding: utf-8 -*-
import unittest
from unittest import mock

import _helpers
import company_sources
import sources
import tap_az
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

    def test_parse_hn(self):
        rows = sources.parse_hn(fixture("hn.json"), "news_tech", "Hacker News")
        self.assertEqual(len(rows), 2)
        self.assertIn("id=2", rows[1]["url"])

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
               "remotive_min_hours": 0,
               "tap_pages": 1,
               "tap_detail_budget": 0}
        with mock.patch("sources.http_get", side_effect=fake_get), \
                mock.patch("company_sources.http_get", side_effect=fake_get), \
                mock.patch("tap_az.http_get", side_effect=fake_get), \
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

    def test_google_news_enabled_when_opted_in(self):
        urls = self._run(True)
        self.assertTrue(any("news.google.com" in u for u in urls))

    def test_job_boards_disabled_company_careers_fetched(self):
        urls = self._run(False)
        for board in ("jobsearch.az", "remoteok.com", "arbeitnow.com",
                      "remotive.com", "jobicy.com", "weworkremotely.com"):
            self.assertFalse(any(board in u for u in urls), board)
        self.assertTrue(any("apihr.kapitalbank.az" in u for u in urls))
        self.assertTrue(any("careers.digitalecosystem.az" in u for u in urls))
        self.assertTrue(any("careers.wolt.com" in u for u in urls))
        self.assertTrue(any(url == company_sources.XALQ_URL for url in urls))
        self.assertTrue(any(url == company_sources.PASHA_URL for url in urls))
        self.assertTrue(any(url == tap_az.TAP_LISTINGS for url in urls))


if __name__ == "__main__":
    unittest.main()
