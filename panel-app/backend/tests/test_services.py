"""Service-layer, migration və yeni API testləri."""

import os
import shutil
import sqlite3
import tempfile
import unittest

from fastapi.testclient import TestClient

from app.db import MIGRATIONS, apply_migrations, connect_state, current_version
from app.main import app
from app.services import analytics as analytics_service
from app.services import items as items_service
from app.services import saved_searches as saved_service
from app.services import state as state_service

client = TestClient(app)
_TMP = tempfile.mkdtemp(prefix="panel-app-services-test-")


def tearDownModule():
    shutil.rmtree(_TMP, ignore_errors=True)


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(_TMP, f"mig-{self.id()}.db")
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row

    def tearDown(self):
        self.conn.close()

    def test_applies_all_migrations_and_is_idempotent(self):
        applied = apply_migrations(self.conn)
        self.assertEqual(applied, [m.version for m in MIGRATIONS])
        self.assertEqual(current_version(self.conn), MIGRATIONS[-1].version)
        self.assertEqual(apply_migrations(self.conn), [])

    def test_legacy_state_tables_upgrade_without_data_loss(self):
        # Köhnə versiya: schema_migrations olmadan mövcud cədvəllər
        self.conn.execute(
            "CREATE TABLE state (uid TEXT NOT NULL, field TEXT NOT NULL, value TEXT, "
            "item_json TEXT, ts TEXT, PRIMARY KEY (uid, field))"
        )
        self.conn.execute(
            "INSERT INTO state (uid, field, value, ts) VALUES ('u1', 'star', '1', '2026-01-01')"
        )
        self.conn.commit()
        apply_migrations(self.conn)
        row = self.conn.execute("SELECT value FROM state WHERE uid='u1'").fetchone()
        self.assertEqual(row["value"], "1")
        tables = {
            row[0] for row in self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        self.assertIn("saved_searches", tables)
        self.assertIn("schema_migrations", tables)

    def test_connect_state_creates_parent_dirs(self):
        nested = os.path.join(_TMP, "nested", "dir", "app.db")
        old = os.environ.get("PANEL_APP_DB")
        os.environ["PANEL_APP_DB"] = nested
        try:
            conn = connect_state()
            try:
                self.assertTrue(os.path.exists(nested))
                self.assertEqual(current_version(conn), MIGRATIONS[-1].version)
            finally:
                conn.close()
        finally:
            if old is None:
                os.environ.pop("PANEL_APP_DB", None)
            else:
                os.environ["PANEL_APP_DB"] = old


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self._saved = {
            key: os.environ.get(key)
            for key in ("PANEL_APP_DB", "PANEL_APP_AUTH_FILE", "PANEL_APP_PASSWORD")
        }
        os.environ["PANEL_APP_DB"] = os.path.join(_TMP, f"svc-{self.id()}.db")
        os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")
        os.environ.pop("PANEL_APP_PASSWORD", None)

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_state_summary_and_bulk(self):
        state_service.set_state("u1", "star", "1", {"uid": "u1", "title": "T"})
        state_service.set_state("u1", "status", "cv")
        state_service.set_state("u2", "read", "1")
        summary = state_service.state_summary()
        self.assertEqual(summary["starred"], 1)
        self.assertEqual(summary["read"], 1)
        self.assertEqual(summary["applied"], 1)
        self.assertEqual(summary["statuses"], {"cv": 1})

        count = state_service.bulk_set_state(
            [
                {"uid": "u3", "field": "star", "value": "1", "item": {"uid": "u3"}},
                {"uid": "u3", "field": "status", "value": "reply"},
            ]
        )
        self.assertEqual(count, 2)
        marks = state_service.load_state()
        self.assertEqual(marks["u3"]["star"], "1")
        self.assertEqual(marks["u3"]["status"], "reply")

    def test_saved_searches_crud(self):
        self.assertEqual(saved_service.list_saved_searches(), [])
        created = saved_service.upsert_saved_search(
            "Python remote", {"kind": "jobs_az", "q": "python"}
        )
        self.assertEqual(created["name"], "Python remote")
        self.assertEqual(created["params"]["q"], "python")

        updated = saved_service.upsert_saved_search("Python remote", {"q": "fastapi"})
        self.assertEqual(updated["id"], created["id"])
        self.assertEqual(len(saved_service.list_saved_searches()), 1)

        other = saved_service.upsert_saved_search("Təqaüdlər", {"kind": "education"})
        self.assertEqual(len(saved_service.list_saved_searches()), 2)
        self.assertTrue(saved_service.delete_saved_search(created["id"]))
        self.assertFalse(saved_service.delete_saved_search(created["id"]))
        self.assertEqual(saved_service.get_saved_search(other["id"])["name"], "Təqaüdlər")

    def test_saved_search_rejects_empty_name(self):
        with self.assertRaises(ValueError):
            saved_service.upsert_saved_search("   ", {})

    def test_get_item_returns_none_for_unknown(self):
        self.assertIsNone(items_service.get_item("does-not-exist-uid"))

    def test_diversify_by_company_interleaves(self):
        rows = [
            {"uid": "a1", "company": "A", "source": "A"},
            {"uid": "a2", "company": "A", "source": "A"},
            {"uid": "a3", "company": "A", "source": "A"},
            {"uid": "b1", "company": "B", "source": "B"},
            {"uid": "b2", "company": "B", "source": "B"},
            {"uid": "t1", "company": "", "source": "Tap.az"},
            {"uid": "t2", "company": "", "source": "Tap.az"},
        ]
        out = items_service.diversify_by_company(rows)
        self.assertEqual([row["uid"] for row in out], ["a1", "b1", "t1", "a2", "b2", "t2", "a3"])

    def test_analytics_sources_and_freshness_shape(self):
        rows = analytics_service.source_stats(5)
        self.assertIn("items", rows)
        summary = analytics_service.dashboard_summary()
        for key in (
            "generated_at",
            "counts",
            "stats",
            "runs",
            "sources",
            "freshness",
            "state",
            "opportunities",
        ):
            self.assertIn(key, summary)
        self.assertIn("total", summary["freshness"])


class NewApiTests(unittest.TestCase):
    def setUp(self):
        self._saved = {
            key: os.environ.get(key)
            for key in ("PANEL_APP_DB", "PANEL_APP_AUTH_FILE", "PANEL_APP_PASSWORD")
        }
        os.environ["PANEL_APP_DB"] = os.path.join(_TMP, f"api-{self.id()}.db")
        os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")
        os.environ.pop("PANEL_APP_PASSWORD", None)

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_bulk_state_endpoint(self):
        r = client.post(
            "/api/state/bulk",
            json={
                "updates": [
                    {"uid": "bulk-1", "field": "star", "value": "1", "item": {"uid": "bulk-1"}},
                    {"uid": "bulk-1", "field": "status", "value": "cv"},
                ]
            },
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["state"]["bulk-1"]["status"], "cv")

    def test_bulk_state_validates_empty(self):
        r = client.post("/api/state/bulk", json={"updates": []})
        self.assertEqual(r.status_code, 422)

    def test_item_detail_unknown_returns_404(self):
        r = client.get("/api/items/unknown-uid")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.json()["error"]["code"], "not_found")

    def test_item_detail_existing(self):
        rows = items_service.query_items(limit=1)
        if not rows:
            self.skipTest("panel.db yoxdur")
        r = client.get(f"/api/items/{rows[0]['uid']}")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["item"]["uid"], rows[0]["uid"])

    def test_analytics_summary_endpoint(self):
        r = client.get("/api/analytics/summary")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertIn("freshness", data)
        self.assertIn("opportunities", data)

    def test_sources_endpoint(self):
        r = client.get("/api/sources?limit=5")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertIsInstance(data["items"], list)

    def test_saved_searches_endpoint_roundtrip(self):
        r = client.post("/api/saved-searches", json={"name": "Test preset", "params": {"q": "x"}})
        self.assertEqual(r.status_code, 200)
        saved = r.json()["item"]
        self.assertEqual(saved["params"], {"q": "x"})

        r = client.get("/api/saved-searches")
        self.assertTrue(any(item["name"] == "Test preset" for item in r.json()["items"]))

        r = client.delete(f"/api/saved-searches/{saved['id']}")
        self.assertEqual(r.status_code, 200)
        r = client.delete(f"/api/saved-searches/{saved['id']}")
        self.assertEqual(r.status_code, 404)


if __name__ == "__main__":
    unittest.main()
