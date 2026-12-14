"""Backend platform testləri: request-id, xəta formatı, başlıqlar, schema, keş."""

import json
import os
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.config import Settings, load_settings
from app.main import app
from app.services import opportunities as repo


class PlatformTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_request_id_header_present(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.headers.get("x-request-id"))

    def test_request_id_is_echoed(self):
        r = self.client.get("/api/health", headers={"X-Request-ID": "test-123"})
        self.assertEqual(r.headers.get("x-request-id"), "test-123")

    def test_security_headers(self):
        r = self.client.get("/api/health")
        self.assertEqual(r.headers.get("x-content-type-options"), "nosniff")
        self.assertEqual(r.headers.get("x-frame-options"), "DENY")
        self.assertEqual(r.headers.get("referrer-policy"), "no-referrer")
        self.assertIn("default-src 'self'", r.headers.get("content-security-policy", ""))

    def test_http_error_envelope(self):
        r = self.client.get("/api/opportunities?kind=bad")
        self.assertEqual(r.status_code, 400)
        body = r.json()
        self.assertEqual(body["error"]["code"], "http_400")
        self.assertEqual(body["error"]["request_id"], r.headers["x-request-id"])
        self.assertIn("job|education", body["detail"])

    def test_validation_error_envelope(self):
        r = self.client.post("/api/state", json={"uid": "", "field": "star"})
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["error"]["code"], "validation_error")

    def test_state_rejects_unknown_field(self):
        r = self.client.post("/api/state", json={"uid": "u1", "field": "hack", "value": "1"})
        self.assertEqual(r.status_code, 422)

    def test_body_limit(self):
        big = {"uid": "u1", "field": "star", "value": "1", "item": {"x": "a" * 1_100_000}}
        r = self.client.post("/api/state", json=big)
        self.assertEqual(r.status_code, 413)
        self.assertEqual(r.json()["error"]["code"], "body_too_large")

    def test_settings_defaults_and_env(self):
        s = Settings()
        self.assertGreaterEqual(s.login_limit, 1)
        os.environ["PANEL_LOGIN_LIMIT"] = "9"
        try:
            self.assertEqual(load_settings().login_limit, 9)
        finally:
            os.environ.pop("PANEL_LOGIN_LIMIT", None)


class CatalogCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, "opportunities")
        os.makedirs(self.dir)
        self.path = os.path.join(self.dir, "a.json")
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump([{"id": "a1", "kind": "job", "title": "A", "levels": []}], fh)

    def tearDown(self):
        repo.clear_catalog_cache()
        self.tmp.cleanup()

    def test_cache_reuses_rows_until_mtime_changes(self):
        repo.clear_catalog_cache()
        original_dir = repo.OPPORTUNITIES_DIR
        original_file = repo.OPPORTUNITIES
        repo.OPPORTUNITIES_DIR = type(original_dir)(self.dir)
        repo.OPPORTUNITIES = type(original_file)(os.path.join(self.dir, "missing.json"))
        try:
            first = repo.load_opportunities()
            self.assertEqual(first[0]["id"], "a1")
            second = repo.load_opportunities()
            self.assertIs(first[0], second[0])  # eyni obyekt → keşdən

            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump({"id": "b"}, fh)  # yanlış format
            os.utime(self.path, (1, 1))
            self.assertEqual(repo.load_opportunities(), [])
        finally:
            repo.OPPORTUNITIES_DIR = original_dir
            repo.OPPORTUNITIES = original_file


if __name__ == "__main__":
    unittest.main()
