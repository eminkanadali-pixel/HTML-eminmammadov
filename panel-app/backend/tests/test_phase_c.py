"""Mərhələ C testləri: xatırlatma təxirə salma, müraciət statistikası, oflayn snapshot."""

import os
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services import state as state_service

client = TestClient(app)
_TMP = tempfile.mkdtemp(prefix="panel-app-phasec-test-")


class PhaseCBase(unittest.TestCase):
    def setUp(self):
        self._saved = {
            key: os.environ.get(key)
            for key in ("PANEL_APP_DB", "PANEL_APP_AUTH_FILE", "PANEL_APP_PASSWORD")
        }
        os.environ["PANEL_APP_DB"] = os.path.join(_TMP, f"c-{self.id()}.db")
        os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")
        os.environ.pop("PANEL_APP_PASSWORD", None)

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class ReminderSnoozeTests(PhaseCBase):
    def test_snooze_sets_future_due_time_and_reopens(self):
        res = client.post(
            "/api/reminders",
            json={
                "title": "Müsahibəyə zəng et",
                "due_at": (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M"),
            },
        )
        self.assertEqual(res.status_code, 200)
        rid = res.json()["item"]["id"]
        client.patch(f"/api/reminders/{rid}", json={"done": True})
        res = client.post(f"/api/reminders/{rid}/snooze", json={"minutes": 90})
        self.assertEqual(res.status_code, 200)
        item = res.json()["item"]
        self.assertFalse(item["done"])
        due = datetime.strptime(item["due_at"], "%Y-%m-%d %H:%M")
        self.assertGreater(due, datetime.now() + timedelta(minutes=60))

    def test_snooze_invalid_minutes(self):
        res = client.post(
            "/api/reminders",
            json={
                "title": "Test",
                "due_at": "2026-12-20 10:00",
            },
        )
        rid = res.json()["item"]["id"]
        bad = client.post(f"/api/reminders/{rid}/snooze", json={"minutes": 1})
        self.assertEqual(bad.status_code, 422)
        missing = client.post("/api/reminders/999999/snooze", json={"minutes": 60})
        self.assertEqual(missing.status_code, 404)


class ApplicationStatsTests(PhaseCBase):
    def test_pipeline_summary_has_rates_funnel_and_stale(self):
        state_service.set_state("u1", "status", "cv", {"title": "A", "company": "X"})
        state_service.set_state("u2", "status", "reply", {"title": "B"})
        state_service.set_state("u3", "status", "interview", {"title": "C"})
        state_service.set_state("u4", "status", "offer", {"title": "D"})
        old = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d %H:%M")
        from app.db.connection import state_connection

        with state_connection() as conn:
            conn.execute("UPDATE state SET ts=? WHERE uid='u1'", (old,))
            conn.commit()
        res = client.get("/api/applications/summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["applied"], 4)
        self.assertEqual(data["response_rate"], 75)
        self.assertEqual(data["interview_rate"], 25)
        self.assertEqual(data["offer_rate"], 25)
        self.assertEqual(data["stale_count"], 1)
        self.assertEqual(
            [row["key"] for row in data["funnel"]], ["cv", "reply", "interview", "offer"]
        )


class SnapshotExportTests(PhaseCBase):
    def test_snapshot_export_is_json(self):
        res = client.get("/api/export/snapshot.json")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["version"], 1)
        for key in ("exported_at", "state", "items", "reminders", "profile", "notes"):
            self.assertIn(key, data)


class DeadlineAlertTests(PhaseCBase):
    def test_milestones_7_2_1_are_created_and_dismissed(self):
        today = datetime.now().date()
        opps = [
            {
                "id": "o7",
                "title": "Təqaüd 7",
                "organization": "Org",
                "deadline": (today + timedelta(days=7)).isoformat(),
            },
            {
                "id": "o2",
                "title": "Təqaüd 2",
                "organization": "Org",
                "deadline": (today + timedelta(days=2)).isoformat(),
            },
            {
                "id": "o1",
                "title": "Təqaüd 1",
                "organization": "Org",
                "deadline": (today + timedelta(days=1)).isoformat(),
            },
            {
                "id": "o20",
                "title": "Təqaüd 20",
                "organization": "Org",
                "deadline": (today + timedelta(days=20)).isoformat(),
            },
        ]
        items = [
            {
                "uid": "job1",
                "title": "Vakansiya",
                "company": "TestCo",
                "deadline": (today + timedelta(days=2)).isoformat(),
                "url": "https://example.com/job1",
            },
        ]
        with (
            patch(
                "app.services.deadline_alerts.opportunities_service.filter_opportunities",
                return_value=opps,
            ),
            patch(
                "app.services.deadline_alerts.items_service.items_with_deadline", return_value=items
            ),
        ):
            res = client.get("/api/notifications/deadlines")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data["total"], 4)
            milestones = {(row["uid"], row["milestone"]) for row in data["items"]}
            self.assertIn(("o7", 7), milestones)
            self.assertIn(("o2", 2), milestones)
            self.assertIn(("o1", 1), milestones)
            self.assertIn(("job1", 2), milestones)
            self.assertNotIn(("o20", 7), milestones)
            alert_id = data["items"][0]["id"]
            dismiss = client.post(f"/api/notifications/deadlines/{alert_id}/dismiss")
            self.assertEqual(dismiss.status_code, 200)
            again = client.get("/api/notifications/deadlines").json()
            self.assertNotIn(alert_id, [row["id"] for row in again["items"]])
            missing = client.post("/api/notifications/deadlines/999999/dismiss")
            self.assertEqual(missing.status_code, 404)


class ItemSnapshotTests(PhaseCBase):
    def test_snapshot_saved_and_readable_after_item_removed(self):
        item = {
            "uid": "snap-1",
            "kind": "jobs_az",
            "title": "Python Developer",
            "url": "https://example.com/job",
            "company": "TestCo",
            "source": "Test",
            "description": "Tam təsvir mətni",
            "score": 5,
        }
        with patch("app.services.snapshots.items_service.get_item", return_value=item):
            res = client.post("/api/items/snap-1/snapshot?fetch_content=false")
            self.assertEqual(res.status_code, 200)
            snap = res.json()["snapshot"]
            self.assertEqual(snap["content_text"], "Tam təsvir mətni")
            self.assertEqual(snap["content_source"], "metadata")
        with patch("app.services.snapshots.items_service.get_item", return_value=None):
            got = client.get("/api/items/snap-1/snapshot")
            self.assertEqual(got.status_code, 200)
            self.assertEqual(got.json()["snapshot"]["title"], "Python Developer")
            detail = client.get("/api/items/snap-1")
            self.assertEqual(detail.status_code, 200)
            self.assertTrue(detail.json()["item"]["offline"])
            self.assertEqual(detail.json()["item"]["title"], "Python Developer")
            missing = client.post("/api/items/unknown-uid/snapshot?fetch_content=false")
            self.assertEqual(missing.status_code, 404)

    def test_extract_text_strips_scripts_and_keeps_meta(self):
        from app.services import snapshots as snapshots_service

        body = "<html><head><meta name='description' content='Qısa təsvir'><style>x</style></head><body><script>evil()</script><h1>Başlıq</h1><p>Mətn</p></body></html>"
        text = snapshots_service.extract_text(body)
        self.assertIn("Qısa təsvir", text)
        self.assertIn("Başlıq", text)
        self.assertNotIn("evil", text)


class CompanyStatsTests(PhaseCBase):
    def test_company_job_stats_shape_and_order(self):
        from app.services import companies as companies_service

        stats = companies_service.company_job_stats(90)
        self.assertIn("companies", stats)
        self.assertIn("history", stats)
        totals = [row["total_jobs"] for row in stats["companies"]]
        self.assertEqual(totals, sorted(totals, reverse=True))
        if stats["companies"]:
            first = stats["companies"][0]
            for key in ("name", "total_jobs", "recent_jobs", "first_at", "last_at", "daily"):
                self.assertIn(key, first)
        res = client.get("/api/companies/stats?days=30")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["days"], 30)


class SettingsRulesTests(PhaseCBase):
    def setUp(self):
        super().setUp()
        self._notify = os.environ.get("PANEL_NOTIFY_CONFIG")
        os.environ["PANEL_NOTIFY_CONFIG"] = os.path.join(_TMP, f"notify-{self.id()}.json")

    def tearDown(self):
        if self._notify is None:
            os.environ.pop("PANEL_NOTIFY_CONFIG", None)
        else:
            os.environ["PANEL_NOTIFY_CONFIG"] = self._notify
        super().tearDown()

    def test_blacklist_and_boost_roundtrip(self):
        res = client.put(
            "/api/settings/notifications",
            json={
                "keywords": ["python", "data"],
                "blacklist_keywords": ["Reklam", "klikbeyt", "reklam"],
                "boost_keywords": ["Süni intellekt", "təqaüd"],
            },
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["keywords"], ["python", "data"])
        self.assertEqual(data["blacklist_keywords"], ["reklam", "klikbeyt"])
        self.assertEqual(data["boost_keywords"], ["süni intellekt", "təqaüd"])
        got = client.get("/api/settings/notifications").json()
        self.assertEqual(got["blacklist_keywords"], ["reklam", "klikbeyt"])
        self.assertEqual(got["boost_keywords"], ["süni intellekt", "təqaüd"])
        # yalnız keywords göndəriləndə qaydalar qorunur
        only_kw = client.put("/api/settings/notifications", json={"keywords": ["qa"]}).json()
        self.assertEqual(only_kw["blacklist_keywords"], ["reklam", "klikbeyt"])
        self.assertEqual(only_kw["boost_keywords"], ["süni intellekt", "təqaüd"])


class ManualWatchTests(PhaseCBase):
    def test_manual_watch_endpoint_returns_official_links(self):
        res = client.get("/api/manual-watch")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["ok"])
        self.assertGreater(data["total"], 0)
        for row in data["items"]:
            self.assertTrue(row["name"])
            self.assertTrue(row["url"].startswith(("http://", "https://")))


class RuleRecommendationsTests(PhaseCBase):
    def setUp(self):
        super().setUp()
        self._notify = os.environ.get("PANEL_NOTIFY_CONFIG")
        os.environ["PANEL_NOTIFY_CONFIG"] = os.path.join(_TMP, f"notify-rules-{self.id()}.json")

    def tearDown(self):
        if self._notify is None:
            os.environ.pop("PANEL_NOTIFY_CONFIG", None)
        else:
            os.environ["PANEL_NOTIFY_CONFIG"] = self._notify
        super().tearDown()

    def test_needs_settings_when_no_rules(self):
        data = client.get("/api/recommendations/rules").json()
        self.assertTrue(data["needs_settings"])
        self.assertEqual(data["items"], [])

    def test_rule_matching_reasons_blacklist_and_company(self):
        client.put(
            "/api/settings/notifications",
            json={
                "keywords": [],
                "interest_keywords": ["bank"],
                "city": "Bakı",
                "source_types": ["jobs_az"],
                "blacklist_keywords": ["reklam"],
            },
        )
        rows = [
            {
                "uid": "r1",
                "kind": "jobs_az",
                "title": "Bank təhlilçisi",
                "company": "Kapital Bank",
                "location": "Bakı",
                "tags": "",
                "description": "",
                "published_ts": 10,
                "source": "Kapital Bank",
            },
            {
                "uid": "r2",
                "kind": "jobs_az",
                "title": "Bank satış",
                "company": "Reklam MMC",
                "location": "Bakı",
                "tags": "",
                "description": "reklam",
                "published_ts": 9,
                "source": "X",
            },
            {
                "uid": "r3",
                "kind": "jobs_remote",
                "title": "Bank remote",
                "company": "BankCo",
                "location": "Remote",
                "tags": "",
                "description": "",
                "published_ts": 8,
                "source": "Y",
            },
            {
                "uid": "r4",
                "kind": "jobs_az",
                "title": "Bank vakansiya",
                "company": "Fərdi işəgötürən",
                "location": "Bakı",
                "tags": "",
                "description": "",
                "published_ts": 7,
                "source": "X",
            },
        ]
        with patch(
            "app.services.job_rules.items_service.query_items",
            side_effect=lambda **kw: rows if kw.get("kind") == "jobs_az" else [],
        ):
            data = client.get("/api/recommendations/rules?limit=8").json()
        self.assertFalse(data["needs_settings"])
        self.assertEqual([row["uid"] for row in data["items"]], ["r1"])
        reasons = data["items"][0]["rule_reasons"]
        self.assertTrue(any("açar söz: bank" in r for r in reasons))
        self.assertTrue(any("şirkət: Kapital Bank" in r for r in reasons))
        self.assertIsNone(data["items"][0]["match_score"])

    def test_list_hides_tap_and_job_seeker_posts(self):
        from app.services import items as items_service

        page = items_service.query_items_page(kind="jobs_az", limit=500, diversify=False)
        self.assertTrue(all(row.get("source") != "Tap.az" for row in page["items"]))
        for row in page["items"]:
            low = (row.get("title") or "").lower()
            self.assertNotIn("axtarıram", low)
            self.assertNotIn("işə ehtiyac", low)


class DailySummaryTests(PhaseCBase):
    def test_daily_summary_shape(self):
        res = client.get("/api/daily-summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["ok"])
        for key in (
            "new_today",
            "top_companies",
            "upcoming_deadlines",
            "top_boosted",
            "source_errors",
        ):
            self.assertIn(key, data)
        self.assertIsInstance(data["new_today"], int)


if __name__ == "__main__":
    unittest.main()
