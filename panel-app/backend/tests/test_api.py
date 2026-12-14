import os
import shutil
import tempfile
import unittest

_TMP = tempfile.mkdtemp(prefix="panel-app-test-")
os.environ["PANEL_APP_DB"] = os.path.join(_TMP, "app.db")
os.environ.pop("PANEL_APP_PASSWORD", None)
os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def tearDownModule():
    shutil.rmtree(_TMP, ignore_errors=True)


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
        catalog_keys = ("abroad_jobs", "abroad_education", "applied", "all")
        items_total = sum(v["total"] for k, v in counts.items() if k not in catalog_keys)
        self.assertEqual(counts["all"]["total"], items_total)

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

    def test_opportunity_filter_employment(self):
        r = client.get("/api/opportunities?kind=job&employment=Contract")
        self.assertEqual(r.status_code, 200)
        self.assertGreaterEqual(r.json()["total"], 1)

    def test_opportunity_meta_extended(self):
        r = client.get("/api/meta")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("languages", data)
        self.assertIn("employment", data)
        self.assertIn("visa", data)

    def test_opportunity_health(self):
        r = client.get("/api/opportunity-health")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertGreaterEqual(data["active"], 1)
        self.assertIn("expiring_soon", data)
        self.assertIn("verified", data)

    def test_state_roundtrip(self):
        item = {
            "uid": "test-state-1",
            "kind": "jobs_az",
            "title": "Test",
            "url": "https://example.com",
            "source": "Test",
        }
        r = client.post(
            "/api/state", json={"uid": "test-state-1", "field": "star", "value": "1", "item": item}
        )
        self.assertEqual(r.status_code, 200)
        r = client.get("/api/state")
        data = r.json()
        self.assertEqual(data["state"]["test-state-1"]["star"], "1")
        self.assertTrue(any(x.get("uid") == "test-state-1" for x in data["items"]))
        r = client.post("/api/state", json={"uid": "test-state-1", "field": "star", "value": "0"})
        self.assertEqual(r.status_code, 200)
        r = client.get("/api/state")
        self.assertFalse(any(x.get("uid") == "test-state-1" for x in r.json()["items"]))

    def test_status_history(self):
        item = {
            "uid": "test-history-1",
            "kind": "jobs_az",
            "title": "History Test",
            "url": "https://example.com",
            "company": "Test Co",
        }
        r = client.post(
            "/api/state",
            json={"uid": "test-history-1", "field": "status", "value": "cv", "item": item},
        )
        self.assertEqual(r.status_code, 200)
        r = client.get("/api/status-history")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(any(x.get("uid") == "test-history-1" for x in r.json()["items"]))
        client.post("/api/state", json={"uid": "test-history-1", "field": "status", "value": ""})

    def test_update_requires_header(self):
        r = client.post("/api/update")
        self.assertEqual(r.status_code, 403)

    def test_update_rejects_bad_origin(self):
        r = client.post(
            "/api/update", headers={"X-Panel-Action": "update", "Origin": "http://evil.test"}
        )
        self.assertEqual(r.status_code, 403)

    def test_bad_kind(self):
        r = client.get("/api/opportunities?kind=bad")
        self.assertEqual(r.status_code, 400)


if __name__ == "__main__":
    unittest.main()
