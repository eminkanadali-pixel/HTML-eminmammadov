import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.routers import admin

client = TestClient(app)
_TMP = tempfile.mkdtemp(prefix="panel-app-admin-test-")


def tearDownModule():
    shutil.rmtree(_TMP, ignore_errors=True)


class AdminEndpointTests(unittest.TestCase):
    def setUp(self):
        self._saved = {
            key: os.environ.get(key) for key in ("PANEL_APP_AUTH_FILE", "PANEL_APP_PASSWORD")
        }
        os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")
        os.environ.pop("PANEL_APP_PASSWORD", None)
        admin.UPDATE_STATE["running"] = False
        admin.UPDATE_STATE["last_started"] = 0.0

    def tearDown(self):
        admin.UPDATE_STATE["running"] = False
        admin.UPDATE_STATE["last_started"] = 0.0
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_update_requires_action_header(self):
        r = client.post("/api/update")
        self.assertEqual(r.status_code, 403)

    def test_update_rejects_foreign_origin(self):
        r = client.post(
            "/api/update",
            headers={"X-Panel-Action": "update", "Origin": "https://evil.example"},
        )
        self.assertEqual(r.status_code, 403)

    def test_update_runs_in_thread(self):
        with patch.object(
            admin, "run_update", return_value={"ok": True, "finished": "2026-12-14 12:00"}
        ) as run:
            r = client.post("/api/update", headers={"X-Panel-Action": "update"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["ok"])
        run.assert_called_once()

    def test_update_conflict_when_running(self):
        admin.UPDATE_STATE["running"] = True
        r = client.post("/api/update", headers={"X-Panel-Action": "update"})
        self.assertEqual(r.status_code, 409)

    def test_update_rate_limited(self):
        admin.UPDATE_STATE["last_started"] = time.time()
        r = client.post("/api/update", headers={"X-Panel-Action": "update"})
        self.assertEqual(r.status_code, 429)

    def test_python_executable_defaults_to_current(self):
        self.assertEqual(admin.python_executable(), sys.executable)


if __name__ == "__main__":
    unittest.main()
