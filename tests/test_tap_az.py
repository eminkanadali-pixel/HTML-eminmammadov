# -*- coding: utf-8 -*-
import json
import os
import tempfile
import unittest
from unittest import mock

import _helpers  # noqa: F401
import tap_az


def _listing_html(ads, contacts=None):
    state = {"ROOT_QUERY": {"adSearch:{}": {"__typename": "AdConnection", "nodes": []}}}
    for index, ad in enumerate(ads):
        ref = "Ad:%d" % index
        state[ref] = ad
        state["ROOT_QUERY"]["adSearch:{}"]["nodes"].append({"__ref": ref})
    for ref, contact in (contacts or {}).items():
        state[ref] = contact
    page = {"props": {"pageProps": {"apolloState": state}}}
    return '<script id="__NEXT_DATA__" type="application/json">%s</script>' % json.dumps(page)


def _detail_html(ad, posting, page_props=None):
    state = {"Ad:1": ad}
    page = {
        "props": {
            "pageProps": {
                "seoFullData": {"jsonLd": [posting]},
                "apolloState": state,
            }
        }
    }
    return '<script id="__NEXT_DATA__" type="application/json">%s</script>' % json.dumps(page)


class TapParsingTests(unittest.TestCase):
    def test_parse_listing_sorted_by_updated_at(self):
        html = _listing_html(
            [
                {
                    "title": "Köhnə elan",
                    "path": "/elanlar/is-elanlari/vakansiyalar/1",
                    "updatedAt": "2026-12-14T10:00:00+04:00",
                    "price": 500,
                    "region": "Bakı",
                    "properties": [{"name": "İxtisas", "value": "Satış"}],
                    "contact": {"__ref": "Contact:1"},
                },
                {
                    "title": "Ən yeni elan",
                    "path": "/elanlar/is-elanlari/vakansiyalar/2",
                    "updatedAt": "2026-12-15T08:39:54+04:00",
                    "price": 0,
                    "region": "Sumqayıt",
                    "properties": [],
                    "contact": None,
                },
            ],
            {"Contact:1": {"__typename": "Contact", "name": "İnsan Resursları"}},
        )
        rows = tap_az.parse_listing(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["title"], "Ən yeni elan")
        self.assertEqual(rows[0]["published"], "2026-12-15 08:39")
        self.assertEqual(rows[1]["salary"], "500 AZN")
        self.assertEqual(rows[1]["contact_name"], "İnsan Resursları")

    def test_parse_detail_extracts_jobposting_contacts_and_company(self):
        posting = {
            "@type": "JobPosting",
            "title": "Python Developer",
            "description": (
                "Şirkətimiz Delta Tech adlanır. Əlaqə: hr@deltatech.az, "
                "+994 12 555 44 33, https://deltatech.az/karyera"
            ),
            "hiringOrganization": {"name": "Delta Tech"},
            "employmentType": "Tam ",
            "validThrough": "2027-01-10T10:00:00+04:00",
            "datePosted": "2026-12-15T09:10:00+04:00",
            "jobLocation": {"address": {"addressLocality": "Bakı"}},
        }
        ad = {
            "title": "Python Developer",
            "path": "/elanlar/is-elanlari/vakansiyalar/10",
            "contact": {"__ref": "Contact:9"},
            "region": "Bakı",
        }
        html = _detail_html(
            ad,
            posting,
            {"Contact:9": {"__typename": "Contact", "name": "HR şöbəsi"}},
        )
        detail = tap_az.parse_detail(html, "https://tap.az/elanlar/is-elanlari/vakansiyalar/10")
        self.assertEqual(detail["company"], "Delta Tech")
        self.assertEqual(detail["company_url"], "https://deltatech.az/karyera")
        self.assertIn("hr@deltatech.az", detail["contact"])
        self.assertIn("+994 12 555 44 33", detail["contact"])
        self.assertEqual(detail["deadline"], "2027-01-10")
        self.assertEqual(detail["location"], "Bakı")
        self.assertTrue(detail["published"].startswith("2026-12-15 09:10"))

    def test_remote_detection_and_build_item(self):
        base = {
            "title": "Uzaqdan Python developer",
            "url": "https://tap.az/elanlar/is-elanlari/vakansiyalar/99",
            "published": "2026-12-15 09:00",
            "published_ts": 1797303600,
            "company": "Delta Tech",
            "location": "Bakı",
            "salary": "1500 AZN",
            "tags": "",
            "description": "Bu iş uzaqdan (remote) görülür",
        }
        item = tap_az.build_item(base)
        self.assertEqual(item["kind"], "jobs_remote")
        self.assertEqual(item["source"], "Tap.az")
        self.assertEqual(item["company_url"], "")
        self.assertEqual(item["uid"], tap_az.make_uid("jobs_remote", base["url"]))

    def test_fetch_tap_with_mocked_http_and_cache(self):
        listing = _listing_html(
            [
                {
                    "title": "Ofis meneceri",
                    "path": "/elanlar/is-elanlari/vakansiyalar/7",
                    "updatedAt": "2026-12-15T08:00:00+04:00",
                    "price": 900,
                    "region": "Bakı",
                }
            ]
        )
        detail_posting = {
            "@type": "JobPosting",
            "title": "Ofis meneceri",
            "description": "Şirkətimiz Beta MMC adlanır. www.beta.az",
            "hiringOrganization": {"name": "Beta MMC"},
            "datePosted": "2026-12-15T08:00:00+04:00",
        }
        detail = _detail_html({}, detail_posting)

        def fake_get(url, timeout=25, headers=None):
            return detail if "/vakansiyalar/7" in url else listing

        with tempfile.TemporaryDirectory() as td:
            cache_path = os.path.join(td, "cache.json")
            with mock.patch.object(tap_az, "CACHE_PATH", cache_path), \
                    mock.patch.object(tap_az, "http_get", side_effect=fake_get), \
                    mock.patch.object(tap_az.time, "sleep", return_value=None):
                items = tap_az.fetch_tap(25, {"tap_pages": 1, "tap_detail_budget": 1})
                self.assertEqual(len(items), 1)
                self.assertEqual(items[0]["company"], "Beta MMC")
                self.assertEqual(items[0]["company_url"], "https://www.beta.az")
                # ikinci çağırış keşdən istifadə edir (detal yenidən çəkilmir)
                calls = []

                def counting_get(url, timeout=25, headers=None):
                    calls.append(url)
                    return listing

                with mock.patch.object(tap_az, "http_get", side_effect=counting_get):
                    items2 = tap_az.fetch_tap(25, {"tap_pages": 1, "tap_detail_budget": 0})
                self.assertEqual(items2[0]["company"], "Beta MMC")
                self.assertEqual(calls, [tap_az.TAP_LISTINGS])


if __name__ == "__main__":
    unittest.main()
