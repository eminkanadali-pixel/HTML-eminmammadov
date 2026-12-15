# -*- coding: utf-8 -*-
"""Yerli qurumların rəsmi karyera/vakansiya/qəbul səhifələrini tapır və adapter yoxlayır.

    python tools/discover_sources.py --out data/vacancy_discovery.json
    python tools/discover_sources.py --tier 1 --workers 8

Hər addım robots.txt yoxlanışı və host başına sorğu fasiləsi ilə gedir.
Heç bir iş elanı aqreqatoru istifadə etmir; yalnız qurumun rəsmi saytı.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import re
import sys
from urllib.parse import urljoin, urlsplit

from common import clean, http_get, make_uid, parse_date
from html_extract import css_select, extract_jsonld_jobs, extract_with_selectors, parse_dom
import source_registry

CAREER_HINTS = re.compile(
    r"(karyera|vakans|vakansi|i[sş] elan|i[sş]ə qəbul|i[sş]e qebul|career|job|vacanc|"
    r"join us|open position|positions|employment|recruit|hr\b|human resources|"
    r"qəbul|qebul|admission|doktorant|phd|scholarship|təqaüd|teqaud|grant|elanlar|"
    r"muraciet|müraciət)",
    re.I,
)
JOB_LINK_HINT = re.compile(
    r"(/job|/jobs/|/vacanc|/vakans|/position|/positions|/career/|/careers/|/apply|"
    r"/elan|/muraciet|/qebul|/admission|/scholarship|/teqaud|/grant|/intern|"
    r"job_id|vacancy_id|position_id|/detail|/vakansiya|/is-elan)",
    re.I,
)
GENERIC_LINK_LABELS = {
    "vakansiyalar", "vakansiya", "karyera", "careers", "career", "jobs", "job",
    "all vacancies", "bütün vakansiyalar", "bax", "ətraflı", "daha çox", "read more",
    "müraciət et", "apply", "qəbul", "admissions", "scholarships", "təqaüdlər",
}
SOCIAL_SKIP = re.compile(
    r"(facebook|instagram|linkedin|twitter|youtube|tiktok|t\.me|telegram|whatsapp|"
    r"mailto:|javascript:|tel:)", re.I
)

# (ad, kateqoriya, kind, [domain namizədləri], tier)
TARGETS: list[tuple[str, str, str, list[str], int]] = [
    # Banklar və sığorta — 1-ci pillə
    ("Kapital Bank", "bank", "jobs_az", ["kapitalbank.az"], 1),
    ("ABB", "bank", "jobs_az", ["abb-bank.az", "abb.az"], 1),
    ("PAŞA Bank", "bank", "jobs_az", ["pashabank.az"], 1),
    ("Unibank", "bank", "jobs_az", ["unibank.az"], 1),
    ("Bank Respublika", "bank", "jobs_az", ["bankrespublika.az"], 1),
    ("AccessBank", "bank", "jobs_az", ["accessbank.az"], 1),
    ("Yelo Bank", "bank", "jobs_az", ["yelobank.az"], 1),
    ("Rabitəbank", "bank", "jobs_az", ["rabitebank.az"], 1),
    ("Xalq Bank", "bank", "jobs_az", ["xalqbank.az"], 1),
    ("Expressbank", "bank", "jobs_az", ["expressbank.az"], 1),
    ("Premium Bank", "bank", "jobs_az", ["premiumbank.az"], 1),
    ("Bank of Baku", "bank", "jobs_az", ["bankofbaku.com"], 1),
    ("TuranBank", "bank", "jobs_az", ["turanbank.az"], 1),
    ("Ziraat Bank Azerbaijan", "bank", "jobs_az", ["ziraatbank.az"], 1),
    ("AFB Bank", "bank", "jobs_az", ["afb.az"], 1),
    ("Leobank", "bank", "jobs_az", ["leobank.az"], 1),
    ("Birbank", "bank", "jobs_az", ["birbank.az", "bir.az"], 1),
    ("PAŞA Sığorta", "insurance", "jobs_az", ["pasha-insurance.az"], 1),
    ("Atəşgah Sığorta", "insurance", "jobs_az", ["ateshgahsigorta.az", "ateshgah-insurance.az"], 1),
    ("Xalq Sığorta", "insurance", "jobs_az", ["xalqinsurance.az", "xalqsigorta.az"], 1),
    # Telekom və IT
    ("Azercell", "telecom", "jobs_az", ["azercell.com"], 1),
    ("Bakcell", "telecom", "jobs_az", ["bakcell.com"], 1),
    ("Nar", "telecom", "jobs_az", ["nar.az"], 1),
    ("Azerconnect", "telecom", "jobs_az", ["azerconnect.az", "azconnect.az"], 1),
    ("AzInTelecom", "telecom", "jobs_az", ["azintelecom.az"], 1),
    ("Cybernet", "it", "jobs_az", ["cybernet.az"], 1),
    ("PASHA Technology", "it", "jobs_az", ["pasha-technology.az", "pashatech.az", "pasha.tech"], 1),
    ("SINAM", "it", "jobs_az", ["sinam.az"], 1),
    ("Innoland", "it", "jobs_az", ["innoland.az"], 1),
    ("STEP IT Academy", "education", "jobs_az", ["stepit.az"], 1),
    ("Code Academy", "education", "jobs_az", ["code.edu.az"], 1),
    # Enerji, neft-qaz, mühəndislik
    ("SOCAR", "energy", "jobs_az", ["socar.az"], 1),
    ("bp Azerbaijan", "energy", "jobs_az", ["bp.com"], 1),
    ("Azərenerji", "energy", "jobs_az", ["azerenerji.gov.az"], 1),
    ("Azərişıq", "energy", "jobs_az", ["azerishiq.az"], 1),
    ("AzerGold", "industry", "jobs_az", ["azergold.az"], 1),
    ("Baku Steel Company", "industry", "jobs_az", ["bakusteel.az"], 1),
    ("SLB", "engineering", "jobs_az", ["slb.com"], 1),
    ("Baker Hughes", "engineering", "jobs_az", ["bakerhughes.com"], 1),
    ("Halliburton", "engineering", "jobs_az", ["halliburton.com"], 1),
    ("Wood", "engineering", "jobs_az", ["woodplc.com"], 1),
    ("Siemens", "engineering", "jobs_az", ["siemens.com"], 1),
    ("Schneider Electric", "engineering", "jobs_az", ["se.com"], 1),
    # Dövlət şirkətləri və nəqliyyat
    ("Azərbaycan Dəmir Yolları", "transport", "jobs_az", ["ady.az"], 1),
    ("AZAL", "transport", "jobs_az", ["azal.az"], 1),
    ("ASCO", "transport", "jobs_az", ["asco.az"], 1),
    ("Bakı Metropoliteni", "transport", "jobs_az", ["metro.gov.az"], 1),
    ("BakuBus", "transport", "jobs_az", ["bakubus.az"], 1),
    ("Azərpoçt", "transport", "jobs_az", ["azerpost.az"], 1),
    ("Avtomobil Yolları Agentliyi", "transport", "jobs_az", ["aayda.gov.az"], 1),
    ("ASAN", "public", "jobs_az", ["asan.gov.az"], 1),
    # Holdinqlər
    ("PASHA Holding", "holding", "jobs_az", ["pashaholding.az"], 1),
    ("NEQSOL Holding", "holding", "jobs_az", ["neqsolholding.com"], 1),
    ("Azersun Holding", "holding", "jobs_az", ["azersun.com"], 1),
    ("Gilan Holding", "holding", "jobs_az", ["gilanholding.az"], 1),
    ("Veysəloğlu Şirkətlər Qrupu", "holding", "jobs_az", ["veyseloglu.az"], 1),
    # Audit və konsaltinq
    ("Deloitte Azerbaijan", "audit", "jobs_az", ["deloitte.com"], 1),
    ("EY Azerbaijan", "audit", "jobs_az", ["ey.com"], 1),
    ("PwC Azerbaijan", "audit", "jobs_az", ["pwc.com"], 1),
    ("KPMG Azerbaijan", "audit", "jobs_az", ["kpmg.com"], 1),
    ("Baker Tilly Azerbaijan", "audit", "jobs_az", ["bakertilly.az"], 1),
    ("Grant Thornton Azerbaijan", "audit", "jobs_az", ["grantthornton.az"], 1),
    ("BDO Azerbaijan", "audit", "jobs_az", ["bdo.az"], 1),
    # Universitetlər
    ("ADA University", "university", "learning", ["ada.edu.az"], 1),
    ("UNEC", "university", "learning", ["unec.edu.az"], 1),
    ("BHOS", "university", "learning", ["bhos.edu.az"], 1),
    ("ADU", "university", "learning", ["adu.edu.az"], 1),
    ("AzTU", "university", "learning", ["aztu.edu.az"], 1),
    ("ASOIU", "university", "learning", ["asoiu.edu.az"], 1),
    ("Xəzər Universiteti", "university", "learning", ["khazar.org"], 1),
    ("Qafqaz Universiteti", "university", "learning", ["qafqaz.edu.az"], 1),
    ("Azərbaycan Tibb Universiteti", "university", "learning", ["amu.edu.az"], 1),
    ("Azərbaycan Dillər Universiteti", "university", "learning", ["adu.edu.az"], 1),
    ("Memarlıq və İnşaat Universiteti", "university", "learning", ["aua.edu.az", "au.edu.az"], 1),
    ("Bakı Mühəndislik Universiteti", "university", "learning", ["beu.edu.az"], 1),
    # Digər
    ("DİM", "public", "learning", ["dim.gov.az"], 1),
    ("Azərbaycan Elmlər Akademiyası", "public", "learning", ["science.gov.az", "amea.az"], 1),
    ("Wolt Azerbaijan", "delivery", "jobs_az", ["wolt.com"], 1),
    ("Bolt Azerbaijan", "delivery", "jobs_az", ["bolt.eu"], 1),
    ("Yango Azerbaijan", "delivery", "jobs_az", ["yango.com"], 1),
    # Beynəlxalq
    ("UNDP", "international", "jobs_remote", ["undp.org"], 1),
    ("UNICEF", "international", "jobs_remote", ["unicef.org"], 1),
    ("World Bank", "international", "jobs_remote", ["worldbank.org"], 1),
    ("EBRD", "international", "jobs_remote", ["ebrd.com"], 1),
    ("ADB", "international", "jobs_remote", ["adb.org"], 1),
    ("AB Nümayəndəliyi Azərbaycan", "international", "jobs_remote", ["eeas.europa.eu"], 1),
    ("GIZ", "international", "jobs_remote", ["giz.de"], 1),
    ("British Council Azerbaijan", "international", "jobs_remote", ["britishcouncil.az"], 1),
    ("ATƏT", "international", "jobs_remote", ["osce.org"], 1),


# 2-ci pillə — marketlər, mağazalar, otellər, tikinti, klinikalar, logistika, avto, təhsil
    ("Bravo", "market", "jobs_az", ["bravo.az"], 2),
    ("Araz Market", "market", "jobs_az", ["arazmarket.az", "arazsupermarket.az"], 2),
    ("OBA Market", "market", "jobs_az", ["oba.az"], 2),
    ("Rahat Market", "market", "jobs_az", ["rahatmarket.az", "rahat.az"], 2),
    ("Bazarstore", "market", "jobs_az", ["bazarstore.az"], 2),
    ("Neptun Market", "market", "jobs_az", ["neptun.az"], 2),
    ("SPAR Azerbaijan", "market", "jobs_az", ["spar.az"], 2),
    ("LC Waikiki Azerbaijan", "retail", "jobs_az", ["lcwaikiki.com"], 2),
    ("DeFacto Azerbaijan", "retail", "jobs_az", ["defacto.com.tr"], 2),
    ("Koton Azerbaijan", "retail", "jobs_az", ["koton.com"], 2),
    ("Kontakt Home", "retail", "jobs_az", ["kontakt.az", "kontakthome.az"], 2),
    ("İrşad", "retail", "jobs_az", ["irsad.az"], 2),
    ("Baku Electronics", "retail", "jobs_az", ["bakuelectronics.az", "baku-electronics.com"], 2),
    ("Port Baku Mall", "mall", "jobs_az", ["portbaku.com", "portbaku.az"], 2),
    ("Gənclik Mall", "mall", "jobs_az", ["genclikmall.az"], 2),
    ("28 Mall", "mall", "jobs_az", ["28mall.az"], 2),
    ("Crescent Mall", "mall", "jobs_az", ["crescentmall.az"], 2),
    ("Four Seasons Baku", "hotel", "jobs_az", ["fourseasons.com"], 2),
    ("Fairmont Baku", "hotel", "jobs_az", ["fairmont.com"], 2),
    ("Hilton Baku", "hotel", "jobs_az", ["hilton.com"], 2),
    ("JW Marriott Baku", "hotel", "jobs_az", ["marriott.com"], 2),
    ("Hyatt Regency Baku", "hotel", "jobs_az", ["hyatt.com"], 2),
    ("InterContinental Baku", "hotel", "jobs_az", ["ihg.com"], 2),
    ("Radisson Baku", "hotel", "jobs_az", ["radissonhotels.com"], 2),
    ("Rixos Quba", "hotel", "jobs_az", ["rixos.com"], 2),
    ("Shahdag Hotel", "hotel", "jobs_az", ["shahdaghotel.com", "shahdag.az"], 2),
    ("PASHA Construction", "construction", "jobs_az", ["pashaconstruction.az"], 2),
    ("Akkord", "construction", "jobs_az", ["akkord.az"], 2),
    ("Azinko", "construction", "jobs_az", ["azinko.az"], 2),
    ("Melissa Group", "construction", "jobs_az", ["melissagroup.az"], 2),
    ("Zeytun Aptek", "clinic", "jobs_az", ["zeytunaptek.az", "zeytun.az"], 2),
    ("Medera Hospital", "clinic", "jobs_az", ["medera.az"], 2),
    ("Liv Hospital Azerbaijan", "clinic", "jobs_az", ["livhospital.az", "livhospital.com"], 2),
    ("Caspian International Hospital", "clinic", "jobs_az", ["caspianhospital.az", "cih.az"], 2),
    ("German Hospital Azerbaijan", "clinic", "jobs_az", ["germanhospital.az"], 2),
    ("DHL Azerbaijan", "logistics", "jobs_az", ["dhl.com"], 2),
    ("FedEx Azerbaijan", "logistics", "jobs_az", ["fedex.com"], 2),
    ("Aramex Azerbaijan", "logistics", "jobs_az", ["aramex.com"], 2),
    ("CEVA Logistics Azerbaijan", "logistics", "jobs_az", ["cevalogistics.com"], 2),
    ("Starex", "logistics", "jobs_az", ["starex.az"], 2),
    ("Camex", "logistics", "jobs_az", ["camex.az"], 2),
    ("166 Cargo", "logistics", "jobs_az", ["166cargo.az", "166.az"], 2),
    ("Toyota Azerbaijan", "auto", "jobs_az", ["toyota.az"], 2),
    ("Hyundai Azerbaijan", "auto", "jobs_az", ["hyundai.az"], 2),
    ("Mercedes-Benz Azerbaijan", "auto", "jobs_az", ["mercedes-benz.az"], 2),
    ("BMW Azerbaijan", "auto", "jobs_az", ["bmw.az"], 2),
    ("Kia Azerbaijan", "auto", "jobs_az", ["kia.az"], 2),
    ("McDonald's Azerbaijan", "food", "jobs_az", ["mcdonalds.az"], 2),
    ("KFC Azerbaijan", "food", "jobs_az", ["kfc.az"], 2),
    ("Burger King Azerbaijan", "food", "jobs_az", ["burgerking.az"], 2),
    ("Domino's Azerbaijan", "food", "jobs_az", ["dominos.az"], 2),
    ("Papa John's Azerbaijan", "food", "jobs_az", ["papajohns.az"], 2),
    ("Coffeemania Azerbaijan", "food", "jobs_az", ["coffeemania.az"], 2),
    ("Landau School", "education", "jobs_az", ["landau.edu.az"], 2),
    ("CELT Colleges", "education", "jobs_az", ["celt.az"], 2),
    ("Baku Oxford School", "education", "jobs_az", ["bakuoxford.az", "bakuoxford.com"], 2),
    ("British School in Baku", "education", "jobs_az", ["britishschool.az", "bsb.az"], 2),
    ("European Azerbaijan School", "education", "jobs_az", ["eas.az", "eas.edu.az"], 2),
]


def slugify(name: str) -> str:
    table = str.maketrans("əğıöşüçƏĞIÖŞÜÇ", "egiosucEGIOSUC")
    slug = re.sub(r"[^a-z0-9]+", "_", name.translate(table).lower()).strip("_")
    return slug or "source"


def _anchors(html: str, base_url: str) -> list[tuple[str, str]]:
    root = parse_dom(html)
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for node in css_select(root, "a"):
        href = node.get("href").strip()
        if not href or SOCIAL_SKIP.search(href):
            continue
        url = urljoin(base_url, href)
        if not url.startswith(("http://", "https://")):
            continue
        if url in seen:
            continue
        seen.add(url)
        text = node.text() or node.get("aria-label") or node.get("title")
        out.append((url, clean(text)))
    return out


def _ats_from_url(url: str) -> dict | None:
    parts = urlsplit(url)
    host = parts.hostname or ""
    path = parts.path.strip("/")
    first = path.split("/")[0] if path else ""
    if "greenhouse.io" in host and first:
        return {
            "provider": "greenhouse",
            "api_url": f"https://boards-api.greenhouse.io/v1/boards/{first}/jobs?content=true",
        }
    if host == "jobs.lever.co" and first:
        return {
            "provider": "lever",
            "api_url": f"https://api.lever.co/v0/postings/{first}?mode=json",
        }
    if "smartrecruiters.com" in host and first:
        return {
            "provider": "smartrecruiters",
            "api_url": f"https://api.smartrecruiters.com/v1/companies/{first}/postings?limit=100",
        }
    if "myworkdayjobs.com" in host and first:
        tenant = host.split(".")[0]
        site = path.split("/")[1] if len(path.split("/")) > 1 else first
        return {
            "provider": "workday",
            "api_url": f"https://{host}/wday/cxs/{tenant}/{site}/jobs",
        }
    if "teamtailor.com" in host and first:
        return {
            "provider": "teamtailor",
            "api_url": f"https://{first}.teamtailor.com/jobs.json",
        }
    return None


def _fetch(url: str, timeout: int):
    return source_registry.polite_get(url, timeout, min_interval=0.5)


def discover(target: tuple[str, str, str, list[str], int], timeout: int = 8) -> dict:
    name, category, kind, domains, tier = target
    rec = {
        "name": name,
        "category": category,
        "kind": kind,
        "tier": tier,
        "homepage": "",
        "homepage_title": "",
        "career_url": "",
        "adapter": "",
        "provider": "",
        "items_count": 0,
        "sample_titles": [],
        "spec": None,
        "status": "unreachable",
        "reason": "",
    }
    home_html = ""
    home_url = ""
    reasons: list[str] = []
    for domain in domains:
        for candidate in (f"https://{domain}/", f"https://www.{domain}/"):
            try:
                if not source_registry.robots_allowed(candidate, timeout=timeout):
                    reasons.append(f"robots: {candidate}")
                    continue
                home_html = _fetch(candidate, timeout)
                home_url = candidate
                break
            except Exception as exc:  # noqa: BLE001
                reasons.append(f"{candidate}: {str(exc)[:70]}")
        if home_html:
            break
    if not home_html:
        rec["reason"] = "; ".join(reasons[:2]) or "sayt açılmadı"
        return rec
    rec["homepage"] = home_url
    root = parse_dom(home_html)
    title_nodes = css_select(root, "title")
    rec["homepage_title"] = title_nodes[0].text()[:120] if title_nodes else ""
    links = _anchors(home_html, home_url)
    candidates: list[tuple[int, str, str]] = []
    for url, text in links:
        if CAREER_HINTS.search(text + " " + url):
            score = 3 if re.search(r"(career|karyera|vacanc|vakans|qebul|admission|scholar|teqaud)", url + " " + text, re.I) else 1
            if re.search(r"(vacanc|vakans|career|karyera|qebul|admission)", urlsplit(url).path, re.I):
                score += 2
            candidates.append((score, url, text))
    candidates.sort(key=lambda item: -item[0])
    seen_candidates: set[str] = set()
    checked_pages: list[dict] = []
    tested = 0
    idx = 0
    while idx < len(candidates) and tested < 8:
        _score, url, text = candidates[idx]
        idx += 1
        if url in seen_candidates:
            continue
        seen_candidates.add(url)
        tested += 1
        career = {"url": url, "text": text[:80], "status": ""}
        checked_pages.append(career)
        ats = _ats_from_url(url)
        if ats:
            try:
                body = _fetch(ats["api_url"], timeout)
                provider = ats["provider"]
                if provider == "workday":
                    career["status"] = "workday POST API tələb edir"
                    continue
                spec = {
                    "id": slugify(name),
                    "name": name,
                    "type": "vacancy",
                    "kind": kind,
                    "adapter": "ats",
                    "provider": provider,
                    "url": ats["api_url"],
                    "home": home_url,
                    "category": category,
                    "max": 100,
                    "enabled": True,
                    "official": True,
                }
                items = source_registry.parse_ats(body, spec)
                if items:
                    rec.update(
                        career_url=url,
                        adapter="ats",
                        provider=provider,
                        items_count=len(items),
                        sample_titles=[it["title"] for it in items[:3]],
                        spec=spec,
                        status="ok",
                        checked_pages=checked_pages,
                    )
                    return rec
                career["status"] = "ATS API boş"
            except Exception as exc:  # noqa: BLE001
                career["status"] = f"ATS xəta: {str(exc)[:70]}"
            continue
        try:
            if not source_registry.robots_allowed(url, timeout=timeout):
                career["status"] = "robots qadağası"
                continue
            body = _fetch(url, timeout)
        except Exception as exc:  # noqa: BLE001
            career["status"] = f"açılmadı: {str(exc)[:70]}"
            continue
        # karyera səhifəsindəki daxili "Vakansiyalar" keçidlərini növbəyə əlavə et
        if len(candidates) < 14:
            for extra_url, extra_text in _anchors(body, url):
                if extra_url == url or extra_url in seen_candidates:
                    continue
                if SOCIAL_SKIP.search(extra_url):
                    continue
                extra_clean = extra_text.strip().lower()
                if extra_clean in GENERIC_LINK_LABELS:
                    continue
                if not re.search(
                    r"(vacanc|vakans|career|karyera|job|qebul|admission|scholar|teqaud|position|open roles|jobs portal|elan)",
                    extra_url + " " + extra_text,
                    re.I,
                ):
                    continue
                candidates.append((5, extra_url, extra_text))
                if len(candidates) >= 14:
                    break
        # 1) JSON-LD JobPosting
        jsonld = extract_jsonld_jobs(body)
        if jsonld:
            spec = {
                "id": slugify(name),
                "name": name,
                "type": "vacancy",
                "kind": kind,
                "adapter": "jsonld",
                "url": url,
                "home": home_url,
                "category": category,
                "max": 100,
                "enabled": True,
                "official": True,
            }
            items = source_registry.parse_jsonld(body, spec)
            if items:
                rec.update(
                    career_url=url,
                    adapter="jsonld",
                    items_count=len(items),
                    sample_titles=[it["title"] for it in items[:3]],
                    spec=spec,
                    status="ok",
                    checked_pages=checked_pages,
                )
                return rec
        # 2) HTML link adapter (real job-like links)
        page_links = _anchors(body, url)
        job_links: list[tuple[str, str]] = []
        for link_url, link_text in page_links:
            if link_url == url or link_url == home_url:
                continue
            if SOCIAL_SKIP.search(link_url):
                continue
            link_clean = link_text.strip().lower()
            if link_clean in GENERIC_LINK_LABELS:
                continue
            if re.search(r"(previous page|next page|go to page|səhifə|page=)", link_url + " " + link_text, re.I):
                continue
            if urlsplit(link_url).path.rstrip("/") == urlsplit(url).path.rstrip("/"):
                continue
            if (
                JOB_LINK_HINT.search(urlsplit(link_url).path + "?" + urlsplit(link_url).query)
                and len(link_text.strip()) >= 8
            ):
                job_links.append((link_url, link_text))
        if job_links:
            spec = {
                "id": slugify(name),
                "name": name,
                "type": "vacancy",
                "kind": kind,
                "adapter": "html",
                "url": url,
                "home": home_url,
                "category": category,
                "url_pattern": JOB_LINK_HINT.pattern,
                "exclude_url_pattern": r"(\?page=|/page/|/tag/|/category/|/author/)",
                "min_title": 8,
                "max": 50,
                "selectors": {"item": "a"},
                "enabled": True,
                "official": True,
            }
            items = source_registry.parse_html(body, spec)
            if items and (len(items) >= 2 or len(items) == 1):
                rec.update(
                    career_url=url,
                    adapter="html",
                    items_count=len(items),
                    sample_titles=[it["title"] for it in items[:3]],
                    spec=spec,
                    status="ok",
                    checked_pages=checked_pages,
                )
                return rec
        # 3) reyestr linklərinin içində ATS/JSON-LD ola bilər
        for link_url, _text in page_links:
            ats = _ats_from_url(link_url)
            if ats and ats["provider"] != "workday":
                try:
                    api_body = _fetch(ats["api_url"], timeout)
                    spec = {
                        "id": slugify(name),
                        "name": name,
                        "type": "vacancy",
                        "kind": kind,
                        "adapter": "ats",
                        "provider": ats["provider"],
                        "url": ats["api_url"],
                        "home": home_url,
                        "category": category,
                        "max": 100,
                        "enabled": True,
                        "official": True,
                    }
                    items = source_registry.parse_ats(api_body, spec)
                    if items:
                        rec.update(
                            career_url=link_url,
                            adapter="ats",
                            provider=ats["provider"],
                            items_count=len(items),
                            sample_titles=[it["title"] for it in items[:3]],
                            spec=spec,
                            status="ok",
                            checked_pages=checked_pages,
                        )
                        return rec
                except Exception:
                    pass
        career["status"] = career["status"] or "elan siyahısı tapılmadı"
    rec["checked_pages"] = checked_pages
    if not candidates:
        rec["status"] = "no_career_link"
        rec["reason"] = "əsas səhifədə karyera/vakansiya/qəbul linki tapılmadı"
    else:
        rec["status"] = "no_jobs"
        rec["reason"] = "; ".join(
            f"{page['url']} — {page['status']}" for page in checked_pages[:3]
        )
        rec["career_url"] = checked_pages[0]["url"]
    return rec


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Rəsmi karyera saytlarını kəşf et")
    parser.add_argument("--tier", type=int, default=1)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--timeout", type=int, default=8)
    parser.add_argument("--out", default="")
    parser.add_argument("--only", default="")
    args = parser.parse_args(argv)
    targets = [t for t in TARGETS if t[4] == args.tier]
    if args.only:
        targets = [t for t in targets if args.only.lower() in t[0].lower()]
    results: list[dict] = []
    with cf.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {pool.submit(discover, target, args.timeout): target for target in targets}
        for fut in cf.as_completed(futures):
            target = futures[fut]
            try:
                rec = fut.result()
            except Exception as exc:  # noqa: BLE001
                rec = {"name": target[0], "status": "error", "reason": str(exc)[:120]}
            results.append(rec)
            print(
                f"[{rec.get('status','?'):15}] {rec.get('name')} | "
                f"{rec.get('adapter') or '-'} | {rec.get('items_count', 0)} | "
                f"{(rec.get('career_url') or rec.get('reason') or '')[:90]}"
            )
    order = {t[0]: i for i, t in enumerate(targets)}
    results.sort(key=lambda row: order.get(row.get("name", ""), 999))
    summary = {
        "generated_at": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"),
        "tier": args.tier,
        "total": len(results),
        "ok": sum(1 for r in results if r.get("status") == "ok"),
        "results": results,
    }
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump(summary, handle, ensure_ascii=False, indent=2)
    print(f"Yekun: {summary['ok']}/{summary['total']} qurumdan real elan çəkildi")
    return 0


if __name__ == "__main__":
    sys.exit(main())
