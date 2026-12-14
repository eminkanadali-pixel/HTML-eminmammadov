# -*- coding: utf-8 -*-
import unittest

import _helpers  # noqa: F401
import company_sources as cs


class CompanyParserTests(unittest.TestCase):
    def test_kapitalbank_api(self):
        body = (
            '{"totalCount":2,"data":['
            '{"id":9259,"header":"Risk mütəxəssisi","location":"Port Baku",'
            '"employmentOpportunity":"Ofisdən işləmək","level":"Mütəxəssis"},'
            '{"id":9260,"header":"Uzaqdan dəstək","location":"Bakı",'
            '"employmentOpportunity":"Distant işləmək","level":"Mütəxəssis"}]}'
        )
        rows = cs.parse_kapitalbank(body)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["source"], "Kapital Bank")
        self.assertEqual(rows[0]["kind"], "jobs_az")
        self.assertEqual(rows[1]["kind"], "jobs_remote")
        self.assertEqual(rows[0]["url"], "https://careers.bir.az/vacancies/9259")
        self.assertIn("Mütəxəssis", rows[0]["tags"])

    def test_azercell_rows(self):
        body = '''
        <table><tr class="data-row">
          <td class="colTitle">
            <a href="/Azercell/job/Baku-Data-Analyst/123/" class="jobTitle-link">Data Analyst</a>
            <span class="jobLocation">Baku, AZ</span>
            <span class="jobDate">Dec 9, 2026</span>
          </td>
        </tr></table>
        '''
        rows = cs.parse_azercell(body)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Data Analyst")
        self.assertEqual(rows[0]["location"], "Baku, AZ")
        self.assertTrue(rows[0]["published"].startswith("2026-12-09"))
        self.assertTrue(rows[0]["url"].startswith("https://careers.digitalecosystem.az/Azercell/job/"))

    def test_xalqbank_items(self):
        body = '''
        <a href="https://glorri.com/xalqbank/635bb75e3ccb6e89a7081be0" target="_blank" class="vacancies__item">
          <span class="vacancies__category">Biznes-analitika şöbəsi</span>
          <h2 class="vacancies__title">Biznes analitik</h2>
          <span class="vacancies__location">Baş ofis</span>
        </a>
        '''
        rows = cs.parse_xalqbank(body)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "Xalq Bank")
        self.assertEqual(rows[0]["title"], "Biznes analitik")
        self.assertEqual(rows[0]["location"], "Baş ofis")
        self.assertEqual(rows[0]["tags"], "Biznes-analitika şöbəsi")

    def test_pashabank_items(self):
        body = '''
        <div class="what-we-do-item">
          <a href="https://glorri.com/pashabank/6b2000293842c6e4de52d0ab">
            <h3>Kiçik Biznes Analitik (Core System)</h3>
            <span>Baş Ofis</span>
          </a>
        </div>
        '''
        rows = cs.parse_pashabank(body)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "PAŞA Bank")
        self.assertEqual(rows[0]["title"], "Kiçik Biznes Analitik (Core System)")
        self.assertEqual(rows[0]["location"], "Baş Ofis")

    def test_wolt_filters_azerbaijan(self):
        body = '''
        <a href="/en/jobs/4/8079337"><div>
          <h3>Support Associate (Azerbaijani &amp; English)</h3>
          <p class="text-base mb-0">Support</p>
          <p class="text-base mb-0">Full-time</p>
          <p class="text-base mb-0">Baku, Azerbaijan</p>
        </div></a>
        <a href="/en/jobs/1/6693347"><div>
          <h3>Berlin Role</h3>
          <p class="text-base mb-0">Engineering</p>
          <p class="text-base mb-0">Berlin, Germany</p>
        </div></a>
        '''
        rows = cs.parse_wolt(body)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "Wolt")
        self.assertEqual(rows[0]["location"], "Baku, Azerbaijan")
        self.assertIn("Full-time", rows[0]["tags"])
        self.assertEqual(
            rows[0]["url"], "https://careers.wolt.com/en/jobs/4/8079337")

    def test_bad_items_skipped(self):
        self.assertEqual(cs.parse_kapitalbank("not json"), [])
        self.assertEqual(cs.parse_wolt(""), [])


if __name__ == "__main__":
    unittest.main()
