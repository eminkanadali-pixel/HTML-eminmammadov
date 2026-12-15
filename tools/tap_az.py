# -*- coding: utf-8 -*-
"""Tap.az iş elanları — rəsmi kategoriya səhifəsindən ən yeni vakansiyalar.

Xüsusiyyətlər:
  * robots.txt-ə uyğun: yalnız açıq kateqoriya və elan səhifələri, kiçik sorğu sayı,
    detal sorğuları arasında fasilə, nəticələrin lokal keşi (`data/tap_cache.json`).
  * Tap.az-ın açıq `__NEXT_DATA__` / JSON-LD JobPosting məlumatı oxunur:
    başlıq, dəqiqə dəqiq tarix, maaş, yer, təsvir, şirkət adı, rəsmi sayt/əlaqə
    (yalnız elan mətnində açıq yazılanlar — məxfi telefonlar açılmır).
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from common import clean, http_get, make_uid

TAP_BASE = "https://tap.az"
TAP_LISTINGS = TAP_BASE + "/elanlar/is-elanlari"
TAP_HOME = TAP_LISTINGS
ROOT = os.environ.get("PANEL_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_PATH = os.path.join(ROOT, "data", "tap_cache.json")
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 SexsiKomekciPanel/2.1"
)
BAKU_TZ = timezone(timedelta(hours=4))
TAP_HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "az,en-US;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache",
    "Pragma": "no-cache",
    "Upgrade-Insecure-Requests": "1",
}
REMOTE_KW = ("remote", "uzaqdan", "distant", "məsafədən", "evdən iş")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:(?:\+994|0)\s?\(?\d{2}\)?[\s\-]?\d{3}[\s\-]?\d{2}[\s\-]?\d{2})")
URL_RE = re.compile(r"(?:https?://|www\.)[^\s\"'<>)]+", re.I)
SKIP_HOSTS = ("tap.az", "tap.azstatic.com", "facebook.com", "instagram.com",
              "linkedin.com", "t.me", "telegram.me", "wa.me", "whatsapp.com",
              "youtube.com", "google.com", "goo.gl")

NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S
)


def _next_page_props(html: str) -> dict[str, Any]:
    match = NEXT_DATA_RE.search(html or "")
    if not match:
        return {}
    try:
        data = json.loads(match.group(1))
    except ValueError:
        return {}
    props = data.get("props") if isinstance(data, dict) else None
    page_props = props.get("pageProps") if isinstance(props, dict) else None
    return page_props if isinstance(page_props, dict) else {}


def _ordered_ads(page_props: dict[str, Any]) -> list[dict[str, Any]]:
    """Apollo state-dən elanları səhifədəki sıra ilə çıxarır."""
    state = page_props.get("apolloState")
    if not isinstance(state, dict):
        return []
    ordered: list[dict[str, Any]] = []
    seen: set[str] = set()

    def collect(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("__typename") == "AdConnection":
                for entry in node.get("nodes") or []:
                    ref = entry.get("__ref") if isinstance(entry, dict) else entry
                    if isinstance(ref, str) and ref.startswith("Ad:") and ref not in seen:
                        ad = state.get(ref)
                        if isinstance(ad, dict) and ad.get("title"):
                            ordered.append(ad)
                            seen.add(ref)
            for value in node.values():
                if isinstance(value, (dict, list)):
                    collect(value)
        elif isinstance(node, list):
            for item in node:
                collect(item)

    root = state.get("ROOT_QUERY")
    if root is not None:
        collect(root)
    if not ordered:
        for key, value in state.items():
            if key.startswith("Ad:") and isinstance(value, dict) and value.get("title"):
                ordered.append(value)
    return ordered


def _parse_dt(value: Any) -> Optional[datetime]:
    raw = str(value or "").strip()
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(BAKU_TZ)
    return dt


def _fmt_dt(dt: Optional[datetime]) -> tuple[str, int]:
    if dt is None:
        return "", 0
    return dt.strftime("%Y-%m-%d %H:%M"), int(dt.timestamp())


def _contact_name(page_props: dict[str, Any], ad: dict[str, Any]) -> str:
    contact = ad.get("contact")
    if not isinstance(contact, dict):
        return ""
    if contact.get("__typename") == "Contact":
        return clean(contact.get("name") or "")
    ref = contact.get("__ref")
    state = page_props.get("apolloState") or {}
    node = state.get(ref) if isinstance(ref, str) else None
    if isinstance(node, dict):
        return clean(node.get("name") or "")
    return ""


def _properties_tags(ad: dict[str, Any]) -> str:
    parts: list[str] = []
    for prop in ad.get("properties") or []:
        if not isinstance(prop, dict):
            continue
        name = clean(prop.get("name") or "")
        value = clean(prop.get("value") or "")
        if not value:
            continue
        if name in ("Fəaliyyət sahəsi", "İxtisas", "Təhsil", "Təcrübə", "İş rejimi", "Yaş"):
            parts.append(value)
        elif len(parts) < 6 and value:
            parts.append(value)
        if len(parts) >= 6:
            break
    return " · ".join(dict.fromkeys(p for p in parts if p))


def _public_urls(text: str) -> list[str]:
    urls: list[str] = []
    for raw in URL_RE.findall(text or ""):
        url = raw.rstrip(".,;:")
        if url.lower().startswith("www."):
            url = "https://" + url
        host = re.sub(r"^https?://", "", url, flags=re.I).split("/")[0].lower()
        if any(host == skip or host.endswith("." + skip) for skip in SKIP_HOSTS):
            continue
        if url not in urls:
            urls.append(url)
    return urls


def extract_contacts(text: str, contact_name: str = "") -> tuple[str, str]:
    """Elan mətnindən açıq yazılmış əlaqə məlumatları və saytı çıxarır."""
    body = text or ""
    emails = list(dict.fromkeys(EMAIL_RE.findall(body)))[:2]
    phones = list(dict.fromkeys(PHONE_RE.findall(body)))[:2]
    urls = _public_urls(body)
    parts: list[str] = []
    if contact_name:
        parts.append(contact_name)
    parts.extend(emails)
    parts.extend(phones)
    contact = " · ".join(parts)[:260]
    company_url = urls[0] if urls else ""
    return contact, company_url


def _company_from(posting: Optional[dict[str, Any]], body: str, fallback: str = "") -> str:
    if posting:
        org = posting.get("hiringOrganization")
        if isinstance(org, dict):
            name = clean(org.get("name") or "")
            if name and name.lower() not in ("confidential", "gizli", "naməlum"):
                return name
    match = re.search(r"şirkət(?:imiz)?\s+([A-ZƏİÖÜÇŞĞ][\w&.\- ]{2,45}?)\s+(?:adlanır|şirkəti)", body, re.I)
    if match:
        return clean(match.group(1))
    return fallback or "Fərdi işəgötürən"


def parse_listing(html: str) -> list[dict[str, Any]]:
    """Kategoriya səhifəsindən ən yeni elanların əsas məlumatı."""
    page = _next_page_props(html)
    ads = _ordered_ads(page)
    out: list[dict[str, Any]] = []
    for ad in ads:
        title = clean(ad.get("title") or "")
        path = str(ad.get("path") or "").strip()
        if not title or not path.startswith("/"):
            continue
        url = TAP_BASE + path
        published_at = _parse_dt(ad.get("updatedAt"))
        published, published_ts = _fmt_dt(published_at)
        price = ad.get("price")
        salary = ""
        try:
            if price and float(price) > 0:
                amount = float(price)
                salary = "%d AZN" % int(amount) if amount.is_integer() else "%.2f AZN" % amount
        except (TypeError, ValueError):
            salary = ""
        shop = ad.get("shop")
        company = ""
        if isinstance(shop, dict):
            company = clean(shop.get("name") or shop.get("title") or "")
        raw = {
            "title": title,
            "url": url,
            "path": path,
            "published": published,
            "published_ts": published_ts,
            "published_at": published_at,
            "salary": salary,
            "location": clean(ad.get("region") or ""),
            "company": company,
            "tags": _properties_tags(ad),
            "contact_name": _contact_name(page, ad),
            "photo": "",
        }
        out.append(raw)
    out.sort(key=lambda row: row["published_ts"], reverse=True)
    return out


def parse_detail(html: str, url: str = "") -> dict[str, Any]:
    """Elan detalından JSON-LD JobPosting + apollo məlumatını çıxarır."""
    page = _next_page_props(html)
    seo = page.get("seoFullData")
    ld_items = seo.get("jsonLd") if isinstance(seo, dict) else None
    posting: Optional[dict[str, Any]] = None
    for entry in ld_items or []:
        if isinstance(entry, dict) and entry.get("@type") == "JobPosting":
            posting = entry
            break
    state = page.get("apolloState") if isinstance(page.get("apolloState"), dict) else {}
    ad: dict[str, Any] = {}
    for key, value in state.items():
        if key.startswith("Ad:") and isinstance(value, dict):
            if value.get("path") == re.sub(r"^https?://tap\.az", "", url):
                ad = value
                break
            if not ad:
                ad = value
    body = clean((posting or {}).get("description") or ad.get("body") or "")
    contact_name = _contact_name(page, ad) if ad else ""
    contact, company_url = extract_contacts(body, contact_name)
    company = _company_from(posting, body, clean(ad.get("shop", {}).get("name") if isinstance(ad.get("shop"), dict) else ""))
    location = ""
    if posting:
        loc = posting.get("jobLocation")
        if isinstance(loc, dict):
            addr = loc.get("address") if isinstance(loc.get("address"), dict) else {}
            location = clean(addr.get("addressLocality") or loc.get("name") or "")
    if not location:
        location = clean(ad.get("region") or "")
    deadline = ""
    employment = ""
    if posting:
        valid = _parse_dt(posting.get("validThrough"))
        deadline = valid.strftime("%Y-%m-%d") if valid else ""
        employment = clean(posting.get("employmentType") or "")
    if not employment and ad:
        props = " ".join(_properties_tags(ad).split(" · "))
        match = re.search(r"(Tam|Yarım|Müqavilə|Distant|Uzaqdan|Təcrübə)[^·]{0,20}", props)
        if match:
            employment = clean(match.group(0))
    dt = None
    if posting:
        dt = _parse_dt(posting.get("datePosted"))
    if dt is None and ad:
        dt = _parse_dt(ad.get("updatedAt"))
    published, published_ts = _fmt_dt(dt)
    return {
        "description": body[:4000],
        "company": company,
        "company_url": company_url,
        "contact": contact,
        "location": location,
        "deadline": deadline,
        "employment_type": employment[:60],
        "published": published,
        "published_ts": published_ts,
    }


def _kind_for(item: dict[str, Any]) -> str:
    blob = " ".join(
        str(item.get(key) or "")
        for key in ("title", "description", "tags", "employment_type", "location")
    ).lower()
    return "jobs_remote" if any(word in blob for word in REMOTE_KW) else "jobs_az"


def build_item(base: dict[str, Any], detail: Optional[dict[str, Any]] = None) -> Optional[dict[str, Any]]:
    merged = dict(base)
    if detail:
        merged.update({k: v for k, v in detail.items() if v not in ("", None, 0, 0.0)})
    kind = _kind_for(merged)
    published_at = merged.get("published_at")
    if isinstance(published_at, datetime):
        published, published_ts = _fmt_dt(published_at)
    else:
        published = str(merged.get("published") or "")
        published_ts = int(merged.get("published_ts") or 0)
    title = clean(merged.get("title") or "")
    url = str(merged.get("url") or "")
    if not title or not url:
        return None
    return {
        "kind": kind,
        "source": "Tap.az",
        "title": title,
        "url": url,
        "published": published,
        "published_ts": published_ts,
        "company": clean(merged.get("company") or "Fərdi işəgötürən"),
        "location": clean(merged.get("location") or ""),
        "salary": clean(merged.get("salary") or ""),
        "tags": clean(merged.get("tags") or ""),
        "image": str(merged.get("photo") or ""),
        "source_url": TAP_HOME,
        "description": clean(merged.get("description") or "")[:4000],
        "contact": clean(merged.get("contact") or "")[:260],
        "company_url": str(merged.get("company_url") or ""),
        "deadline": str(merged.get("deadline") or ""),
        "employment_type": clean(merged.get("employment_type") or ""),
        "score": int(merged.get("score") or 55),
        "uid": make_uid(kind, url),
    }


def _load_cache() -> dict[str, dict[str, Any]]:
    try:
        with open(CACHE_PATH, encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_cache(cache: dict[str, dict[str, Any]]) -> None:
    cutoff = time.time() - 30 * 86400
    cleaned: dict[str, dict[str, Any]] = {}
    for url, entry in cache.items():
        if not isinstance(entry, dict):
            continue
        if float(entry.get("ts") or 0) >= cutoff:
            cleaned[url] = entry
    if len(cleaned) > 400:
        latest = sorted(cleaned.items(), key=lambda kv: kv[1].get("ts", 0), reverse=True)[:400]
        cleaned = dict(latest)
    try:
        os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
        with open(CACHE_PATH, "w", encoding="utf-8") as handle:
            json.dump(cleaned, handle, ensure_ascii=False)
    except OSError:
        pass


def fetch_tap(timeout: int = 25, cfg: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
    cfg = cfg or {}
    pages = int(cfg.get("tap_pages", 2))
    detail_budget = int(cfg.get("tap_detail_budget", 10))
    cache = _load_cache()
    collected: dict[str, dict[str, Any]] = {}
    for page_num in range(1, max(1, pages) + 1):
        url = TAP_LISTINGS + ("?page=%d" % page_num if page_num > 1 else "")
        html = http_get(url, timeout, headers=TAP_HEADERS)
        for base in parse_listing(html):
            collected.setdefault(base["url"], base)
        if page_num < pages:
            time.sleep(1.0)
    candidates = sorted(collected.values(), key=lambda row: row["published_ts"], reverse=True)[:45]
    items: list[dict[str, Any]] = []
    changed = False
    for base in candidates:
        detail = None
        cached = cache.get(base["url"])
        if isinstance(cached, dict) and cached.get("detail"):
            detail = cached["detail"]
        elif detail_budget > 0:
            try:
                detail_html = http_get(base["url"], timeout, headers=TAP_HEADERS)
                detail = parse_detail(detail_html, base["url"])
                cache[base["url"]] = {"ts": time.time(), "detail": detail}
                changed = True
                detail_budget -= 1
                time.sleep(1.2)
            except Exception:  # noqa: BLE001 - detal alınmasa əsas məlumat qalır
                detail = None
        item = build_item(base, detail)
        if item:
            items.append(item)
    if changed:
        _save_cache(cache)
    items.sort(key=lambda row: row["published_ts"], reverse=True)
    return items
