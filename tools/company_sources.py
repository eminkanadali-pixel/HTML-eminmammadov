# -*- coding: utf-8 -*-
"""Şirkətlərin RƏSMİ karyera səhifələrindən vakansiya toplayıcıları.

Prinsip:
  * Yalnız şirkətin öz karyera portalları (və ya onun brendli ATS səhifəsi).
  * İş elanı aqreqatorları (jobsearch, RemoteOK, Remotive, Arbeitnow və s.) YOXDUR.
  * Başlıq + rəsmi link saxlanılır; tam mətn köçürülmür.

Hər fetcher `timeout` qəbul edib item siyahısı qaytarır.
"""

from __future__ import annotations

import json
import re
import urllib.parse
from datetime import datetime

from common import clean, http_get, make_uid, parse_date

AZERCELL_URL = "https://careers.digitalecosystem.az/Azercell/search/?q=&sortColumn=referencedate&sortDirection=desc"
KAPITAL_API = "https://apihr.kapitalbank.az/api/Vacancy/vacancies?Skip=0&Take=100&SortField=&OrderBy="
XALQ_URL = "https://www.xalqbank.az/en/personal/bank-en/vacancies"
PASHA_URL = "https://careers.pashabank.az/az/page/vakansiyalar"
WOLT_URL = "https://careers.wolt.com/en/jobs"

# WAF bəzi şirkət saytlarında sadə bot UA-nı bloklayır; brauzer UA-sı + layihə adı
HONEST_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 SexsiKomekciPanel/2.1"
)

COMPANY_HOMES = {
    "Azercell": "https://careers.digitalecosystem.az/Azercell/",
    "Kapital Bank": "https://careers.bir.az/",
    "Xalq Bank": "https://www.xalqbank.az/",
    "PAŞA Bank": "https://careers.pashabank.az/",
    "Wolt": "https://careers.wolt.com/",
}
COMPANY_SOURCE_NAMES = tuple(COMPANY_HOMES.keys())
# İctimai statik sayta buraxılan vakansiya mənbələri (rəsmi şirkət portalları + Tap.az)
PUBLIC_JOB_SOURCES = COMPANY_SOURCE_NAMES + ("Tap.az",)
COMPANY_WEBSITES = {
    "Azercell": "https://www.azercell.com/",
    "Kapital Bank": "https://www.kapitalbank.az/",
    "Xalq Bank": "https://www.xalqbank.az/",
    "PAŞA Bank": "https://www.pashabank.az/",
    "Wolt": "https://wolt.com/",
}


def _job(company, title, url, *, location="", published="", tags="", kind="jobs_az"):
    title = clean(title)
    url = (url or "").strip()
    if not title or not url.startswith("http"):
        return None
    txt, ts = parse_date(published)
    return {
        "kind": kind,
        "source": company,
        "title": title,
        "url": url,
        "published": txt,
        "published_ts": ts,
        "company": company,
        "location": clean(location),
        "salary": "",
        "tags": clean(tags),
        "image": "",
        "source_url": COMPANY_HOMES.get(company, ""),
        "description": "",
        "contact": "",
        "company_url": COMPANY_WEBSITES.get(company, ""),
        "deadline": "",
        "employment_type": "",
        "uid": make_uid(kind, url),
    }


def _az_date(text):
    """'Dec 9, 2026' / '9 Dec 2026' -> common.parse_date formatı."""
    raw = clean(text)
    if not raw:
        return ""
    for fmt in ("%b %d, %Y", "%d %b %Y", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw, fmt)
            return dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    return ""


# --------------------------------------------------------------------------
# Kapital Bank — careers.bir.az (rəsmi API)
# --------------------------------------------------------------------------
def parse_kapitalbank(body):
    try:
        data = json.loads(body)
    except ValueError:
        return []
    rows = data.get("data") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return []
    out = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        vid = str(row.get("id") or "").strip()
        header = row.get("header") or ""
        if not vid or not header:
            continue
        opportunity = str(row.get("employmentOpportunity") or "")
        is_remote = any(k in opportunity.lower() for k in ("distant", "remote", "uzaq"))
        tags = " · ".join(
            part
            for part in (
                row.get("level") or "",
                opportunity,
                row.get("employmentType") or "",
            )
            if part and str(part) != "None"
        )
        item = _job(
            "Kapital Bank",
            header,
            "https://careers.bir.az/vacancies/%s" % vid,
            location=row.get("location") or "",
            tags=tags,
            kind="jobs_remote" if is_remote else "jobs_az",
        )
        if item:
            out.append(item)
    return out


def fetch_kapitalbank(timeout=25):
    body = http_get(
        KAPITAL_API,
        timeout,
        headers={"Accept": "application/json", "Referer": "https://careers.bir.az/"},
    )
    return parse_kapitalbank(body)


# --------------------------------------------------------------------------
# Azercell — SAP SuccessFactors karyera portalı
# --------------------------------------------------------------------------
def parse_azercell(body):
    out = []
    rows = re.findall(r'<tr[^>]*class="[^"]*data-row[^"]*"[^>]*>(.*?)</tr>', body, re.S | re.I)
    for row in rows:
        match = re.search(
            r'<a[^>]+href="([^"]*?/job/[^"]+)"[^>]*class="jobTitle-link"[^>]*>(.*?)</a>',
            row,
            re.S | re.I,
        )
        if not match:
            continue
        href, title = match.group(1), match.group(2)
        url = urllib.parse.urljoin("https://careers.digitalecosystem.az", clean(href))
        loc_match = re.search(r'<span class="jobLocation"[^>]*>\s*(.*?)\s*</span>', row, re.S | re.I)
        date_match = re.search(r'<span class="jobDate"[^>]*>\s*(.*?)\s*</span>', row, re.S | re.I)
        location = clean(loc_match.group(1)) if loc_match else ""
        published = _az_date(date_match.group(1)) if date_match else ""
        item = _job(
            "Azercell",
            title,
            url,
            location=location,
            published=published,
            tags="Azercell",
        )
        if item:
            out.append(item)
    return out


def fetch_azercell(timeout=25):
    return parse_azercell(http_get(AZERCELL_URL, timeout))


# --------------------------------------------------------------------------
# Xalq Bank — xalqbank.az karyera səhifəsi (Glorri brendli linklər)
# --------------------------------------------------------------------------
def parse_xalqbank(body):
    out = []
    pattern = re.compile(
        r'<a[^>]+href="(https://glorri\.com/xalqbank/[a-f0-9]+)"[^>]*class="vacancies__item"[^>]*>(.*?)</a>',
        re.S | re.I,
    )
    for match in pattern.finditer(body):
        url, inner = match.group(1), match.group(2)
        title_match = re.search(r'class="vacancies__title"[^>]*>(.*?)</h2>', inner, re.S | re.I)
        cat_match = re.search(r'class="vacancies__category"[^>]*>(.*?)</span>', inner, re.S | re.I)
        loc_match = re.search(r'class="vacancies__location"[^>]*>(.*?)</span>', inner, re.S | re.I)
        if not title_match:
            continue
        item = _job(
            "Xalq Bank",
            title_match.group(1),
            url,
            location=loc_match.group(1) if loc_match else "",
            tags=cat_match.group(1) if cat_match else "",
        )
        if item:
            out.append(item)
    return out


def fetch_xalqbank(timeout=25):
    return parse_xalqbank(http_get(XALQ_URL, timeout))


# --------------------------------------------------------------------------
# PAŞA Bank — careers.pashabank.az
# --------------------------------------------------------------------------
def parse_pashabank(body):
    out = []
    pattern = re.compile(
        r'<a href="(https://glorri\.com/pashabank/[a-f0-9]+)">\s*'
        r"<h3>(.*?)</h3>\s*<span>(.*?)</span>\s*</a>",
        re.S | re.I,
    )
    for match in pattern.finditer(body):
        url, title, location = match.group(1), match.group(2), match.group(3)
        item = _job("PAŞA Bank", title, url, location=location)
        if item:
            out.append(item)
    return out


def fetch_pashabank(timeout=25):
    return parse_pashabank(
        http_get(PASHA_URL, timeout, headers={"User-Agent": HONEST_BROWSER_UA})
    )


# --------------------------------------------------------------------------
# Wolt — careers.wolt.com (yalnız Azərbaycan lokasiyaları)
# --------------------------------------------------------------------------
def parse_wolt(body):
    out = []
    pattern = re.compile(
        r'<a[^>]+href="(/en/jobs/\d+/\d+)"[^>]*>(.*?)</a>',
        re.S | re.I,
    )
    for match in pattern.finditer(body):
        href, inner = match.group(1), match.group(2)
        title_match = re.search(r"<h3[^>]*>(.*?)</h3>", inner, re.S | re.I)
        if not title_match:
            continue
        details = [
            clean(part)
            for part in re.findall(r'<p class="text-base mb-0">(.*?)</p>', inner, re.S | re.I)
        ]
        if not any("azerbaijan" in part.lower() for part in details):
            continue
        location = next(part for part in details if "azerbaijan" in part.lower())
        tags = " · ".join(part for part in details if part != location)
        item = _job(
            "Wolt",
            title_match.group(1),
            urllib.parse.urljoin("https://careers.wolt.com", href),
            location=location,
            tags=tags,
        )
        if item:
            out.append(item)
    return out


def fetch_wolt(timeout=25):
    return parse_wolt(http_get(WOLT_URL, timeout))


COMPANY_FETCHERS = (
    ("Kapital Bank", fetch_kapitalbank),
    ("Azercell", fetch_azercell),
    ("Xalq Bank", fetch_xalqbank),
    ("PAŞA Bank", fetch_pashabank),
    ("Wolt", fetch_wolt),
)
