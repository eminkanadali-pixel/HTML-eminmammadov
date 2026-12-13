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


if __name__ == "__main__":
    unittest.main()
