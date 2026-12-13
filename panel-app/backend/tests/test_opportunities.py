"""Opportunity filter tests with synthetic rows (no network, no real data writes)."""

import unittest
from datetime import date, timedelta

from app import repository as repo


def _row(**over):
    base = {
        "id": "x1",
        "kind": "job",
        "title": "Engineer",
        "organization": "ACME",
        "country": "DE",
        "levels": ["mid"],
        "funding_type": "salary",
        "language": "English",
        "employment_type": "Full-time",
        "visa_sponsorship": "Yes",
        "category": "IT",
        "deadline": "Varies",
        "status": "active",
        "verified": True,
        "featured": False,
    }
    base.update(over)
    return base


class OpportunityFilterTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            _row(id="a"),
            _row(id="b", verified=False),
            _row(id="c", deadline=(date.today() + timedelta(days=3)).isoformat()),
            _row(id="d", deadline=(date.today() - timedelta(days=2)).isoformat()),
            _row(id="e", status="archived"),
        ]
        self._orig = repo.load_opportunities
        repo.load_opportunities = lambda: self.rows

    def tearDown(self):
        repo.load_opportunities = self._orig

    def ids(self, **kwargs):
        return [r["id"] for r in repo.filter_opportunities(**kwargs)]

    def test_expired_and_archived_hidden(self):
        ids = self.ids()
        self.assertIn("a", ids)
        self.assertNotIn("d", ids)
        self.assertNotIn("e", ids)

    def test_verified_filter(self):
        ids = self.ids(verified=True)
        self.assertIn("a", ids)
        self.assertNotIn("b", ids)

    def test_deadline_days_filter(self):
        ids = self.ids(deadline_days=7)
        self.assertEqual(ids, ["c"])

    def test_deadline_days_excludes_variies(self):
        self.assertNotIn("a", self.ids(deadline_days=30))

    def test_query_and_kind(self):
        self.assertEqual(self.ids(q="acme"), ["a", "b", "c"])
        self.assertNotIn("d", self.ids(q="acme"))
        self.assertEqual(self.ids(kind="education"), [])

    def test_meta_from_synthetic_rows(self):
        meta = repo.opportunity_meta()
        self.assertIn("IT", meta["categories"])
        self.assertIn("English", meta["languages"])


class RealCatalogDeadlineTests(unittest.TestCase):
    """Verified deadline metadata from official pages (see docs/SPRINT-2G.md)."""

    def ids(self, **kwargs):
        return {r["id"]: r for r in repo.filter_opportunities(**kwargs)}

    def test_eiffel_has_verified_iso_deadline(self):
        row = self.ids(kind="education")["edu-eiffel"]
        self.assertEqual(row["deadline"], "2027-01-06")
        self.assertIn("campusfrance", row["deadline_url"])
        self.assertEqual(row["deadline_checked"], "2026-12-13")

    def test_chevening_and_cgsd_present_with_notes(self):
        rows = self.ids(kind="education")
        self.assertIn("chevening.org", rows["edu-chevening"]["deadline_url"])
        self.assertIn("17 oktyabr", rows["edu-cgsd"]["deadline_note"])

    def test_vanier_archived_hidden(self):
        rows = self.ids(kind="education")
        self.assertNotIn("edu-vanier", rows)

    def test_deadline_note_present_for_variable_programs(self):
        rows = self.ids(kind="education")
        for rid in ("edu-erasmus-mundus", "edu-mext", "edu-fulbright", "edu-daad", "edu-pearson"):
            self.assertTrue(rows[rid].get("deadline_note"), rid)
            self.assertTrue(rows[rid].get("deadline_url"), rid)

    def test_kaust_and_epfl_have_verified_dates(self):
        rows = self.ids(kind="education")
        self.assertEqual(rows["edu-kaust"]["deadline"], "2027-01-03")
        self.assertIn("KAUST Fellowship", rows["edu-kaust"]["deadline_note"])
        self.assertEqual(rows["edu-epfl"]["deadline"], "2026-12-15")
        self.assertIn("15 dekabr", rows["edu-epfl"]["deadline_note"])

    def test_turkiye_burslari_points_to_official_calendar(self):
        row = self.ids(kind="education")["edu-turkiye-burslari"]
        self.assertEqual(row["deadline"], "Varies")
        self.assertTrue(row["deadline_url"].startswith("https://turkiyeburslari.gov.tr/"))

    def test_study_in_europe_uses_official_ec_portal(self):
        row = self.ids(kind="education")["edu-study-europe"]
        self.assertEqual(row["organization"], "European Commission")
        self.assertIn("education.ec.europa.eu/study-in-europe", row["official_url"])
        self.assertNotIn("studyineurope.eu", row["official_url"])

    def test_portal_cards_have_check_dates_and_notes(self):
        rows = self.ids()
        for rid in ("edu-nl", "edu-se", "edu-japan", "edu-finland", "edu-norway", "edu-jasso"):
            self.assertEqual(rows[rid]["deadline_checked"], "2026-12-13", rid)
            self.assertTrue(rows[rid]["deadline_note"], rid)
        for rid in ("job-eures", "job-usajobs", "job-canada", "job-sweden", "job-finland"):
            self.assertEqual(rows[rid]["deadline_checked"], "2026-12-13", rid)
            self.assertTrue(rows[rid]["deadline_note"], rid)

    def test_jet_notes_maintenance_with_embassy_fallback(self):
        row = self.ids()["job-jet"]
        self.assertIn("səfirliy", row["deadline_note"])

    def test_stale_cards_reduced_to_known_unverified(self):
        rep = repo.deadline_report(30)
        stale = {x["id"] for x in rep["stale"]}
        self.assertLessEqual(len(stale), 6)
        self.assertIn("edu-educationusa", stale)
        self.assertNotIn("edu-nl", stale)


class DeadlineReportTests(unittest.TestCase):
    def test_real_catalog_report_shape(self):
        rep = repo.deadline_report(30)
        self.assertGreaterEqual(rep["total"], 20)
        self.assertIn("stale", rep)
        self.assertIn("missing_iso", rep)
        ids = {x["id"] for x in rep["missing_iso"]}
        self.assertIn("edu-turkiye-burslari", ids)
        self.assertNotIn("edu-kaust", ids)

    def test_stale_detection_with_synthetic_rows(self):
        fresh = date.today().isoformat()
        old = (date.today() - timedelta(days=45)).isoformat()
        rows = [
            {
                "id": "fresh",
                "title": "F",
                "kind": "education",
                "deadline": "Varies",
                "deadline_checked": fresh,
                "status": "active",
            },
            {
                "id": "old",
                "title": "O",
                "kind": "education",
                "deadline": "Varies",
                "deadline_checked": old,
                "status": "active",
            },
            {
                "id": "none",
                "title": "N",
                "kind": "education",
                "deadline": "Varies",
                "status": "active",
            },
            {
                "id": "expired",
                "title": "E",
                "kind": "education",
                "deadline": (date.today() - timedelta(days=1)).isoformat(),
                "deadline_checked": fresh,
                "status": "active",
            },
        ]
        orig = repo.load_opportunities
        repo.load_opportunities = lambda: rows
        try:
            rep = repo.deadline_report(30)
        finally:
            repo.load_opportunities = orig
        stale = {x["id"] for x in rep["stale"]}
        self.assertNotIn("fresh", stale)
        self.assertIn("old", stale)
        self.assertIn("none", stale)
        self.assertEqual([x["id"] for x in rep["expired"]], ["expired"])


if __name__ == "__main__":
    unittest.main()
