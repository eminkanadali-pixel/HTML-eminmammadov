"""Xatırlatmalar, ağıllı axtarış, CRM xülasəsi və sistem/backup testləri."""

import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services import reminders as reminders_service
from app.services import search as search_service
from app.services import state as state_service

client = TestClient(app)
_TMP = tempfile.mkdtemp(prefix="panel-app-more-test-")


def tearDownModule():
    shutil.rmtree(_TMP, ignore_errors=True)


class MoreFeatureBase(unittest.TestCase):
    def setUp(self):
        self._saved = {
            key: os.environ.get(key)
            for key in (
                "PANEL_APP_DB",
                "PANEL_APP_AUTH_FILE",
                "PANEL_APP_PASSWORD",
                "PANEL_BACKUP_DIR",
            )
        }
        os.environ["PANEL_APP_DB"] = os.path.join(_TMP, f"more-{self.id()}.db")
        os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")
        os.environ["PANEL_BACKUP_DIR"] = os.path.join(_TMP, f"backup-{self.id()}")
        os.environ.pop("PANEL_APP_PASSWORD", None)

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class ReminderServiceTests(unittest.TestCase):
    def setUp(self):
        self._old = os.environ.get("PANEL_APP_DB")
        os.environ["PANEL_APP_DB"] = os.path.join(_TMP, f"rem-{self.id()}.db")

    def tearDown(self):
        if self._old is None:
            os.environ.pop("PANEL_APP_DB", None)
        else:
            os.environ["PANEL_APP_DB"] = self._old

    def test_normalize_due(self):
        self.assertEqual(reminders_service.normalize_due("2026-12-20"), "2026-12-20")
        self.assertEqual(reminders_service.normalize_due("2026-12-20T14:30"), "2026-12-20 14:30")
        self.assertEqual(reminders_service.normalize_due("2026-12-20 14:30"), "2026-12-20 14:30")
        with self.assertRaises(ValueError):
            reminders_service.normalize_due("sabah")

    def test_reminder_crud_and_summary(self):
        first = reminders_service.create_reminder("Müsahibəyə zəng", "2027-01-10 10:00", "job-1")
        self.assertFalse(first["done"])
        second = reminders_service.create_reminder("CV yenilə", "2026-01-01", "job-2")
        self.assertEqual(len(reminders_service.list_reminders()), 2)
        updated = reminders_service.update_reminder(first["id"], done=True)
        self.assertTrue(updated["done"])
        self.assertEqual(len(reminders_service.list_reminders(include_done=False)), 1)
        summary = reminders_service.reminders_summary()
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["open"], 1)
        self.assertEqual(summary["overdue"], 1)
        self.assertTrue(reminders_service.delete_reminder(second["id"]))
        self.assertFalse(reminders_service.delete_reminder(second["id"]))


class ReminderApiTests(MoreFeatureBase):
    def test_reminders_roundtrip(self):
        r = client.post(
            "/api/reminders",
            json={"title": "Müsahibə", "due_at": "2027-02-01 12:00", "uid": "job-9"},
        )
        self.assertEqual(r.status_code, 200)
        reminder = r.json()["item"]
        r = client.get("/api/reminders")
        self.assertEqual(len(r.json()["items"]), 1)

        r = client.patch(f"/api/reminders/{reminder['id']}", json={"done": True})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["item"]["done"])

        r = client.delete(f"/api/reminders/{reminder['id']}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(client.delete(f"/api/reminders/{reminder['id']}").status_code, 404)

    def test_reminder_validation(self):
        r = client.post("/api/reminders", json={"title": "X", "due_at": "səhv"})
        self.assertEqual(r.status_code, 422)
        r = client.post("/api/reminders", json={"title": "", "due_at": "2027-01-01"})
        self.assertEqual(r.status_code, 422)


class SearchTests(MoreFeatureBase):
    def test_rank_rows_prefers_title_and_phrase(self):
        rows = [
            {
                "uid": "a",
                "title": "Senior Python Developer",
                "company": "ACME",
                "tags": "python",
                "description": "",
                "published_ts": 100,
            },
            {
                "uid": "b",
                "title": "Ofis meneceri",
                "company": "Python MMC",
                "tags": "",
                "description": "python bilmək arzuolunandır",
                "published_ts": 200,
            },
        ]
        ranked = search_service.rank_rows(rows, "python developer")
        self.assertEqual(ranked[0]["uid"], "a")
        self.assertGreater(ranked[0]["search_score"], ranked[1]["search_score"])
        self.assertEqual(search_service.rank_rows(rows, ""), [])
        self.assertEqual(search_service.rank_rows(rows, "xyz"), [])

    def test_search_endpoint(self):
        r = client.get("/api/search?q=bank&limit=5")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["query"], "bank")
        self.assertLessEqual(len(data["items"]), 5)

    def test_search_endpoint_empty_query(self):
        r = client.get("/api/search?q=")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["items"], [])


class ApplicationsTests(MoreFeatureBase):
    def test_pipeline_summary_endpoint(self):
        state_service.set_state("app-1", "star", "1", {"uid": "app-1", "title": "Test"})
        state_service.set_state("app-1", "status", "cv")
        state_service.set_state("app-2", "status", "interview")
        client.post("/api/notes", json={"uid": "app-1", "body": "HR ilə söhbət"})
        client.post("/api/reminders", json={"title": "Zəng", "due_at": "2027-01-02"})

        r = client.get("/api/applications/summary")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["starred"], 1)
        self.assertEqual(data["applied"], 2)
        self.assertEqual(data["by_status"]["cv"], 1)
        self.assertEqual(data["by_status"]["interview"], 1)
        self.assertEqual(data["response_rate"], 50)
        self.assertEqual(len(data["entries"]), 2)
        self.assertEqual(data["notes"]["total"], 1)
        self.assertEqual(data["reminders"]["total"], 1)


class SystemTests(MoreFeatureBase):
    def test_system_info(self):
        r = client.get("/api/system/info")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["app"], "panel-app")
        self.assertGreaterEqual(data["migration_version"], 5)
        self.assertIn("state_db", data)

    def test_backup_roundtrip(self):
        r = client.post("/api/backup")
        self.assertEqual(r.status_code, 200)
        backup = r.json()["backup"]
        self.assertTrue(backup["name"].startswith("panel-app-backup-"))
        self.assertTrue(os.path.exists(backup["path"]))

        r = client.get("/api/backups")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(any(item["name"] == backup["name"] for item in r.json()["items"]))

    def test_backup_uses_env_directory(self):
        with patch.dict(os.environ, {"PANEL_BACKUP_DIR": os.path.join(_TMP, "env-backups")}):
            r = client.post("/api/backup")
        self.assertEqual(r.status_code, 200)
        self.assertIn("env-backups", r.json()["backup"]["path"])


if __name__ == "__main__":
    unittest.main()
