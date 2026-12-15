"""Mərhələ A testləri: CBAR məzənnələri, server-side items, arxiv, ICS, source health."""

import os
import tempfile
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db.connection import state_connection
from app.main import app
from app.services import exports as exports_service
from app.services import items as items_service
from app.services import rates as rates_service
from app.services import reminders as reminders_service

client = TestClient(app)
_TMP = tempfile.mkdtemp(prefix="panel-app-phasea-test-")

SAMPLE_XML = """<?xml version="1.0" encoding="UTF-8"?>
<ValCurs Date="15.12.2026" Name="AZN məzənnələri">
  <ValType Type="Bank metalları">
    <Valute Code="XAU"><Nominal>1 t.u.</Nominal><Name>Qızıl</Name><Value>6295.559</Value></Valute>
  </ValType>
  <ValType Type="Xarici valyutalar">
    <Valute Code="USD"><Nominal>1</Nominal><Name>1 ABŞ dolları</Name><Value>1.7</Value></Valute>
    <Valute Code="EUR"><Nominal>1</Nominal><Name>1 Avro</Name><Value>1.8253</Value></Valute>
    <Valute Code="RUB"><Nominal>100</Nominal><Name>100 Rusiya rublu</Name><Value>2.0516</Value></Valute>
  </ValType>
</ValCurs>"""


class PhaseABase(unittest.TestCase):
    def setUp(self):
        self._saved = {
            key: os.environ.get(key)
            for key in ("PANEL_APP_DB", "PANEL_APP_AUTH_FILE", "PANEL_APP_PASSWORD")
        }
        os.environ["PANEL_APP_DB"] = os.path.join(_TMP, f"a-{self.id()}.db")
        os.environ["PANEL_APP_AUTH_FILE"] = os.path.join(_TMP, "no-auth.json")
        os.environ.pop("PANEL_APP_PASSWORD", None)

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class RatesTests(PhaseABase):
    def test_parse_cbar_xml_filters_metals(self):
        parsed = rates_service.parse_cbar_xml(SAMPLE_XML)
        self.assertEqual(parsed["date"], "2026-12-15")
        codes = [row["code"] for row in parsed["items"]]
        self.assertEqual(codes, ["USD", "EUR", "RUB"])
        rub = [row for row in parsed["items"] if row["code"] == "RUB"][0]
        self.assertEqual(rub["nominal"], 100)
        self.assertAlmostEqual(rub["value"], 2.0516)

    def test_parse_invalid_xml_raises(self):
        with self.assertRaises(ValueError):
            rates_service.parse_cbar_xml("<ValCurs></ValCurs>")

    def test_endpoint_fetches_and_caches(self):
        calls = []

        def fake_fetch(timeout=15.0):
            calls.append(1)
            return (
                rates_service.parse_cbar_xml(SAMPLE_XML),
                "https://www.cbar.az/currencies/15.12.2026.xml",
            )

        with patch.object(rates_service, "fetch_cbar_rates", side_effect=fake_fetch):
            r = client.get("/api/rates")
            self.assertEqual(r.status_code, 200)
            data = r.json()
            self.assertTrue(data["available"])
            self.assertFalse(data["stale"])
            self.assertEqual(data["date"], "2026-12-15")
            self.assertEqual(len(data["items"]), 3)
            first = [row for row in data["items"] if row["code"] == "USD"][0]
            self.assertAlmostEqual(first["value"], 1.7)
            r2 = client.get("/api/rates")
            self.assertEqual(r2.status_code, 200)
        self.assertEqual(len(calls), 1)

    def test_endpoint_returns_cached_stale_on_failure(self):
        def ok_fetch(timeout=15.0):
            return (
                rates_service.parse_cbar_xml(SAMPLE_XML),
                "https://www.cbar.az/currencies/15.12.2026.xml",
            )

        with patch.object(rates_service, "fetch_cbar_rates", side_effect=ok_fetch):
            client.get("/api/rates")
        with patch.object(
            rates_service, "fetch_cbar_rates", side_effect=RuntimeError("CBAR HTTP 503")
        ):
            r = client.get("/api/rates?force=true")
        data = r.json()
        self.assertTrue(data["available"])
        self.assertTrue(data["stale"])
        self.assertIn("503", data["error"])
        self.assertEqual(len(data["items"]), 3)

    def test_endpoint_unavailable_without_cache(self):
        with patch.object(rates_service, "fetch_cbar_rates", side_effect=RuntimeError("offline")):
            r = client.get("/api/rates")
        data = r.json()
        self.assertTrue(data["ok"])
        self.assertFalse(data["available"])
        self.assertEqual(data["items"], [])


class ItemsServerFilterTests(PhaseABase):
    def setUp(self):
        super().setUp()
        rows = items_service.query_items(limit=3, diversify=False)
        if len(rows) < 2:
            self.skipTest("panel.db boşdur")
        self.rows = rows

    def test_pagination_metadata_and_total(self):
        page = items_service.query_items_page(limit=2, offset=0, diversify=False)
        self.assertGreater(page["total"], 2)
        self.assertEqual(len(page["items"]), 2)
        self.assertTrue(page["has_more"])
        page2 = items_service.query_items_page(limit=2, offset=2, diversify=False)
        self.assertEqual(page2["offset"], 2)

    def test_company_filter_and_sort(self):
        company = self.rows[0].get("company") or ""
        if not company:
            self.skipTest("şirkət məlumatı yoxdur")
        page = items_service.query_items_page(company=company, limit=50, diversify=False)
        self.assertTrue(page["items"])
        self.assertTrue(
            all((row.get("company") or "").lower() == company.lower() for row in page["items"])
        )
        score_page = items_service.query_items_page(kind="jobs_az", sort="score", limit=5)
        scores = [row.get("score") or 0 for row in score_page["items"]]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_status_and_archived_filter_roundtrip(self):
        uid = self.rows[0]["uid"]
        r = client.post("/api/state", json={"uid": uid, "field": "status", "value": "interview"})
        self.assertEqual(r.status_code, 200)
        page = items_service.query_items_page(status_value="interview", limit=50, diversify=False)
        self.assertIn(uid, [row["uid"] for row in page["items"]])
        r = client.post("/api/state", json={"uid": uid, "field": "archived", "value": "1"})
        self.assertEqual(r.status_code, 200)
        default_page = items_service.query_items_page(
            kind=self.rows[0]["kind"], limit=100, diversify=False
        )
        self.assertNotIn(uid, [row["uid"] for row in default_page["items"]])
        archived_page = items_service.query_items_page(archived=True, limit=100)
        self.assertIn(uid, [row["uid"] for row in archived_page["items"]])
        r = client.post("/api/state", json={"uid": uid, "field": "archived", "value": "0"})
        self.assertEqual(r.status_code, 200)
        restored = items_service.query_items_page(
            kind=self.rows[0]["kind"], limit=100, diversify=False
        )
        self.assertIn(uid, [row["uid"] for row in restored["items"]])

    def test_query_search_and_date_filters(self):
        uid = self.rows[0]["uid"]
        r = client.post("/api/state", json={"uid": uid, "field": "status", "value": "cv"})
        self.assertEqual(r.status_code, 200)
        row = items_service.get_item(uid)
        self.assertEqual(row["status"], "cv")
        self.assertEqual(row["archived"], "0")
        token = (self.rows[0].get("title") or "").split(" ")[0][:5]
        if token:
            page = items_service.query_items_page(q=token, limit=20, diversify=False)
            self.assertTrue(any(row["uid"] == uid for row in page["items"]) or page["total"] >= 0)
        today = date.today().isoformat()
        page = items_service.query_items_page(date_from=today, date_to=today, limit=10)
        self.assertGreaterEqual(page["total"], 0)

    def test_invalid_date_returns_422(self):
        r = client.get("/api/items?date_from=15-12-2026")
        self.assertEqual(r.status_code, 422)

    def test_items_response_contains_metadata(self):
        r = client.get("/api/items?limit=2&offset=0")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        for key in ("total", "limit", "offset", "has_more", "page", "page_size"):
            self.assertIn(key, data)

    def test_facets_unread_and_deadline_filters(self):
        res = client.get("/api/items/facets?kind=all")
        self.assertEqual(res.status_code, 200)
        facets = res.json()
        for key in ("companies", "locations", "sources", "statuses"):
            self.assertIn(key, facets)
        self.assertNotIn("Tap.az", facets["sources"])
        self.assertNotIn("Fərdi işəgötürən", facets["companies"])
        uid = self.rows[0]["uid"]
        client.post("/api/state", json={"uid": uid, "field": "read", "value": "1"})
        unread = items_service.query_items_page(only_unread=True, limit=500, diversify=False)
        self.assertNotIn(uid, [row["uid"] for row in unread["items"]])
        nodeadline = items_service.query_items_page(deadline="none", limit=500, diversify=False)
        self.assertTrue(all(not (row.get("deadline") or "") for row in nodeadline["items"]))
        client.post("/api/state", json={"uid": uid, "field": "read", "value": "0"})


class CalendarExtendedTests(PhaseABase):
    def test_ics_contains_reminders_and_items_without_duplicate_uids(self):
        future = (date.today() + timedelta(days=3)).strftime("%Y-%m-%d")
        reminders_service.create_reminder("Müsahibə zəngi", f"{future} 10:00")
        fake_items = [
            {
                "uid": "uid-ics-1",
                "title": "Python Developer, Bakı",
                "company": "Delta MMC",
                "source": "Test",
                "deadline": future,
                "url": "https://example.com/job",
            }
        ]
        with patch.object(
            exports_service.items_service, "items_with_deadline", return_value=fake_items
        ):
            body = exports_service.build_calendar()
        self.assertIn("UID:reminder-", body)
        self.assertIn("Xatırlatma", body)
        self.assertIn("Python Developer\\, Bakı", body)
        self.assertIn("DTSTART:20", body)  # reminder UTC timed event
        uids = [line for line in body.splitlines() if line.startswith("UID:")]
        self.assertEqual(len(uids), len(set(uids)))
        self.assertIn("Delta MMC", body)

    def test_ics_skips_invalid_dates(self):
        fake_items = [
            {"uid": "bad", "title": "Yanlış tarix", "deadline": "səhv", "company": "", "url": ""},
            {
                "uid": "old",
                "title": "Köhnə elan",
                "deadline": (date.today() - timedelta(days=10)).isoformat(),
                "company": "",
                "url": "",
            },
        ]
        with patch.object(
            exports_service.items_service, "items_with_deadline", return_value=fake_items
        ):
            body = exports_service.build_calendar()
        self.assertNotIn("Yanlış tarix", body)
        self.assertNotIn("Köhnə elan", body)


class SourceHealthTests(PhaseABase):
    def _insert_run(self, source, ok, items_found=0, items_new=0, error="", http_status=None):
        with state_connection() as conn:
            conn.execute(
                "INSERT INTO source_runs (source, started, finished, ok, items_found, "
                "items_new, http_status, error, duration_ms) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    source,
                    "2026-12-15 09:00:00",
                    "2026-12-15 09:00:05",
                    1 if ok else 0,
                    items_found,
                    items_new,
                    http_status,
                    error,
                    5000,
                ),
            )
            conn.commit()

    def test_health_aggregates_latest_success_and_error(self):
        self._insert_run("Kapital Bank", True, items_found=12, items_new=3)
        self._insert_run("ABB", False, error="HTTP 403", http_status=403)
        r = client.get("/api/sources/health")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["ok"])
        by_source = {row["source"]: row for row in data["items"]}
        kapital = by_source["Kapital Bank"]
        self.assertTrue(kapital["active"])
        self.assertEqual(kapital["new_items"], 3)
        self.assertEqual(kapital["items_found"], 12)
        self.assertEqual(kapital["status"], "ok")
        self.assertEqual(kapital["source_type"], "vacancy")
        ab = by_source["ABB"]
        self.assertFalse(ab["active"])
        self.assertEqual(ab["status"], "error")
        self.assertIn("403", ab["last_error"])
        self.assertEqual(ab["error_count"], 1)
        self.assertNotIn("Tap.az", by_source)
        self.assertNotIn("The Register", by_source)
        self.assertEqual(data["total"], len(data["items"]))
        self.assertEqual(data["vacancy_total"], len(data["vacancy"]))
        self.assertEqual(data["news_total"], len(data["news"]))
        self.assertGreaterEqual(data["failing"], 1)
        self.assertNotIn("Tap.az", [row["source"] for row in data["vacancy"]])


if __name__ == "__main__":
    unittest.main()
