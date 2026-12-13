# -*- coding: utf-8 -*-
import unittest

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class PanelApiTests(unittest.TestCase):
    def test_health(self):
        r = client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["service"], "panel-app")
        self.assertEqual(data["database"], "ok")
        self.assertGreaterEqual(data["opportunities"], 20)

    def test_counts(self):
        r = client.get("/api/counts")
        self.assertEqual(r.status_code, 200)
        counts = r.json()["counts"]
        self.assertIn("jobs_az", counts)
        self.assertGreaterEqual(counts["abroad_jobs"]["total"], 5)
        self.assertGreaterEqual(counts["abroad_education"]["total"], 10)

    def test_items(self):
        r = client.get("/api/items?kind=jobs_az&limit=5")
        self.assertEqual(r.status_code, 200)
        self.assertLessEqual(len(r.json()["items"]), 5)

    def test_opportunities_education(self):
        r = client.get("/api/opportunities?kind=education")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertGreaterEqual(data["total"], 10)
        self.assertTrue(all(x["kind"] == "education" for x in data["items"]))

    def test_opportunity_filter_country(self):
        r = client.get("/api/opportunities?country=JP")
        self.assertEqual(r.status_code, 200)
        self.assertGreaterEqual(r.json()["total"], 1)

    def test_bad_kind(self):
        r = client.get("/api/opportunities?kind=bad")
        self.assertEqual(r.status_code, 400)


if __name__ == "__main__":
    unittest.main()
