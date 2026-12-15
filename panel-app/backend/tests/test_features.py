"""Profil/uyğunluq, qeydlər, tənzimləmələr, şirkətlər, kalendar və export testləri."""

import json
import os
import shutil
import tempfile
import time
import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.services import items as items_service
from app.services import profile as profile_service

client = TestClient(app)
_TMP = tempfile.mkdtemp(prefix="panel-app-features-test-")


def tearDownModule():
    shutil.rmtree(_TMP, ignore_errors=True)


class FeatureTestBase(unittest.TestCase):
    def setUp(self):
        self._saved = {
            key: os.environ.get(key)
            for key in (
                "PANEL_APP_DB",
                "PANEL_APP_AUTH_FILE",
                "PANEL_APP_PASSWORD",
                "PANEL_NOTIFY_CONFIG",
            )
        }
        os.environ["PANEL_APP_DB"] = os.path.join(_TMP, f"feat-{self.id()}.db")
        os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")
        os.environ["PANEL_NOTIFY_CONFIG"] = os.path.join(_TMP, f"notify-{self.id()}.json")
        os.environ.pop("PANEL_APP_PASSWORD", None)

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class MatchingTests(unittest.TestCase):
    def test_score_is_higher_for_matching_job(self):
        profile = {
            "skills": ["python", "fastapi", "sql"],
            "headline": "Backend Developer",
            "remote_pref": "remote",
            "location": "Bakı",
            "min_salary": 1000,
            "experience_years": 3,
        }
        good = {
            "kind": "jobs_remote",
            "title": "Senior Python Backend Developer",
            "tags": "python · fastapi · sql",
            "description": "FastAPI backend, remote work",
            "location": "Bakı",
            "salary": "2500 AZN",
            "published_ts": int(time.time()),
        }
        weak = {
            "kind": "jobs_az",
            "title": "Aşpaz tələb olunur",
            "tags": "iaşə",
            "description": "Mətbəxdə iş",
            "location": "Gəncə",
            "salary": "500 AZN",
            "published_ts": int(time.time()) - 40 * 86400,
        }
        good_result = profile_service.match_score(good, profile)
        weak_result = profile_service.match_score(weak, profile)
        self.assertGreater(good_result["score"], 60)
        self.assertLess(weak_result["score"], good_result["score"])
        self.assertTrue(any("Bacarıqlar" in r for r in good_result["reasons"]))

    def test_non_job_and_empty_profile_get_zero(self):
        item = {"kind": "news_az", "title": "Python xəbəri"}
        profile = {"skills": ["python"]}
        self.assertEqual(profile_service.match_score(item, profile)["score"], 0)
        self.assertEqual(
            profile_service.match_score({"kind": "jobs_az", "title": "Python"}, {})["score"], 0
        )

    def test_enrich_with_match_adds_fields(self):
        profile_service.save_profile({"skills": ["python"], "headline": "Backend developer"})
        try:
            rows = items_service.query_items(kind="all", limit=3)
            self.assertTrue(all("match_score" in row for row in rows))
        finally:
            profile_service.clear_profile()


class ProfileApiTests(FeatureTestBase):
    def test_profile_put_get_delete(self):
        r = client.put(
            "/api/profile",
            json={
                "full_name": "Emin Məmmədov",
                "headline": "Backend Developer",
                "skills": ["Python", "FastAPI", "python"],
                "experience_years": 3,
                "languages": ["AZ", "EN"],
                "remote_pref": "hybrid",
                "location": "Bakı",
                "min_salary": 1200,
            },
        )
        self.assertEqual(r.status_code, 200)
        data = r.json()["profile"]
        self.assertEqual(data["skills"], ["Python", "FastAPI"])
        self.assertEqual(data["experience_years"], 3)
        self.assertIn("updated_at", data)

        r = client.get("/api/profile")
        self.assertEqual(r.json()["profile"]["full_name"], "Emin Məmmədov")

        r = client.delete("/api/profile")
        self.assertTrue(r.json()["ok"])
        self.assertEqual(client.get("/api/profile").json()["profile"]["full_name"], "")

    def test_profile_validation(self):
        r = client.put("/api/profile", json={"experience_years": -1})
        self.assertEqual(r.status_code, 422)

    def test_recommendations_without_profile(self):
        r = client.get("/api/recommendations")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertFalse(data["has_profile"])
        self.assertEqual(data["items"], [])

    def test_recommendations_with_profile(self):
        client.put(
            "/api/profile", json={"skills": ["python", "developer"], "headline": "Developer"}
        )
        r = client.get("/api/recommendations?limit=5")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["has_profile"])
        self.assertLessEqual(len(data["items"]), 5)
        for item in data["items"]:
            self.assertIn("match_score", item)


class NotesApiTests(FeatureTestBase):
    def test_notes_crud(self):
        r = client.post(
            "/api/notes",
            json={"uid": "job-1", "body": "HR ilə danışdım", "kind": "contact"},
        )
        self.assertEqual(r.status_code, 200)
        note = r.json()["item"]
        self.assertEqual(note["uid"], "job-1")
        note_id = note["id"]

        r = client.get("/api/notes?uid=job-1")
        self.assertEqual(r.json()["items"][0]["id"], note_id)

        r = client.patch(
            f"/api/notes/{note_id}", json={"body": "Müsahibə təyin olundu", "kind": "interview"}
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["item"]["kind"], "interview")

        r = client.delete(f"/api/notes/{note_id}")
        self.assertEqual(r.status_code, 200)
        r = client.delete(f"/api/notes/{note_id}")
        self.assertEqual(r.status_code, 404)

    def test_notes_validation(self):
        r = client.post("/api/notes", json={"uid": "", "body": "x"})
        self.assertEqual(r.status_code, 422)
        r = client.post("/api/notes", json={"uid": "u1", "body": "x", "kind": "hack"})
        self.assertEqual(r.status_code, 422)
        r = client.post("/api/notes", json={"uid": "u1", "body": ""})
        self.assertEqual(r.status_code, 422)


class SettingsApiTests(FeatureTestBase):
    def test_notifications_settings_roundtrip(self):
        r = client.get("/api/settings/notifications")
        self.assertEqual(r.status_code, 200)
        self.assertIn("keywords", r.json())

        r = client.put(
            "/api/settings/notifications",
            json={"keywords": ["Python", " python ", "Remote", "data"]},
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["keywords"], ["python", "remote", "data"])

        payload = json.loads(open(os.environ["PANEL_NOTIFY_CONFIG"], encoding="utf-8").read())
        self.assertEqual(payload["keywords"], ["python", "remote", "data"])

        r = client.get("/api/settings/notifications")
        self.assertEqual(r.json()["keywords"], ["python", "remote", "data"])


class CatalogApiTests(FeatureTestBase):
    def test_companies_endpoint(self):
        r = client.get("/api/companies")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertGreaterEqual(data["total"], 5)
        ids = {item["id"] for item in data["items"]}
        self.assertIn("kapital-bank", ids)
        self.assertNotIn("tap-az", ids)
        for item in data["items"]:
            self.assertTrue(item["careers_url"].startswith("http"))

    def test_calendar_ics(self):
        r = client.get("/api/calendar.ics")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/calendar", r.headers.get("content-type", ""))
        body = r.text
        self.assertIn("BEGIN:VCALENDAR", body)
        self.assertIn("END:VCALENDAR", body)
        self.assertIn("BEGIN:VEVENT", body)
        self.assertIn("DTSTART;VALUE=DATE:", body)

    def test_export_items_csv(self):
        r = client.get("/api/export/items.csv?kind=all&limit=10")
        self.assertEqual(r.status_code, 200)
        self.assertIn("text/csv", r.headers.get("content-type", ""))
        header = r.text.splitlines()[0]
        self.assertIn("uid,kind,title", header)

    def test_export_state_json(self):
        client.post("/api/state", json={"uid": "exp-1", "field": "star", "value": "1"})
        r = client.get("/api/export/state.json")
        self.assertEqual(r.status_code, 200)
        data = json.loads(r.text)
        self.assertIn("exported_at", data)
        self.assertEqual(data["state"]["exp-1"]["star"], "1")
        self.assertIn("profile", data)


if __name__ == "__main__":
    unittest.main()
