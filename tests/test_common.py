# -*- coding: utf-8 -*-
import json
import os
import tempfile
import unittest
from unittest import mock

import _helpers  # noqa: F401
import common


class CommonTests(unittest.TestCase):
    def test_clean_entities_and_tags(self):
        self.assertEqual(common.clean("<b>Şəki</b> &amp; Bakı"), "Şəki & Bakı")
        self.assertEqual(common.clean("  a\n\t b  "), "a b")
        self.assertEqual(common.clean(None), "")

    def test_parse_date_formats(self):
        for value in ("Sat, 12 Dec 2026 10:00:00 GMT",
                      "2026-12-12T10:00:00Z",
                      "1796923854"):
            text, ts = common.parse_date(value)
            self.assertTrue(text)
            self.assertGreater(ts, 0)
        self.assertEqual(common.parse_date(""), ("", 0))
        self.assertEqual(common.parse_date("Bu gün")[1], 0)

    def test_dedupe_and_freshen(self):
        rows = [{"url": "https://a"}, {"url": "https://A"},
                {"title": "b"}, {"title": "b"}]
        self.assertEqual(len(common.dedupe(rows)), 2)
        now = int(common.datetime.now().timestamp())
        items = [{"published_ts": now}, {"published_ts": now - 10 * 3600},
                 {"published_ts": 0}]
        fresh = common.freshen(items, 1)
        self.assertEqual(len(fresh), 2)

    def test_load_config_merges_defaults(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "config.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"city": "X", "enable_google_news": True}, f)
            cfg = common.load_config(path)
            self.assertEqual(cfg["city"], "X")
            self.assertTrue(cfg["enable_google_news"])
            self.assertIn("timeout", cfg)
            self.assertFalse(common.DEFAULT_CONFIG["enable_google_news"])

    def test_parse_int_and_home(self):
        self.assertEqual(common.parse_int("7", 0, 1, 5), 5)
        self.assertEqual(common.parse_int("x", 9), 9)
        self.assertEqual(common.home_for("RemoteOK"), "https://remoteok.com/")
        self.assertEqual(common.home_for("Report.az (AZ)"), "https://report.az/")
        self.assertEqual(common.home_for("Naməlum"), "")

    def test_source_state(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "source_state.json")
            with mock.patch.object(common, "SOURCE_STATE_PATH", path), \
                    mock.patch.object(common, "DATA_DIR", td):
                self.assertTrue(common.is_due("Remotive", 6))
                common.mark_fetched("Remotive")
                self.assertFalse(common.is_due("Remotive", 6))
                self.assertTrue(common.is_due("Remotive", 0))

    def test_robots_allowed(self):
        common._ROBOTS_CACHE.clear()
        body = "User-agent: *\nDisallow: /private\nAllow: /\n"
        with mock.patch("common.http_get", return_value=body):
            self.assertFalse(common.robots_allowed("https://example.com/private"))
            self.assertTrue(common.robots_allowed("https://example.com/public"))
        common._ROBOTS_CACHE.clear()
        with mock.patch("common.http_get", side_effect=OSError("no net")):
            self.assertFalse(common.robots_allowed("https://example.com/x"))


if __name__ == "__main__":
    unittest.main()
