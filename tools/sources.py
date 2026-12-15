# -*- coding: utf-8 -*-
"""
Menbe registri ve parser-ler.
kind: news_az | news_tech | jobs_az | jobs_remote | learning
"""
import json
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime

from common import (clean, dedupe, freshen, home_for, http_get, load_config,
                    make_uid, parse_date)
import company_sources
import news_filter
import source_registry

TECH_KW = ["texnologiya", "texnoloji", "süni intellekt", "süni zəka", "rəqəmsal",
           "rəqəmsallaşma", "internet", "onlayn", "kiber", "kiberhücum", "proqram",
           "proqramçı", "startap", "startup", "start-up", "robot", "robotexnika",
           "dron", "smartfon", "kompüter", "noutbuk", "çip", "yarımkeçirici",
           "elektron imza", "mygov", "e-hökumət", "sosial şəbəkə", "bulud",
           "data mərkəzi", "kosmik", "peyk", "vatsap", "telegram", "google",
           "apple", "microsoft", "openai", "chatgpt", "tiktok", "blokçeyn",
           "kriptovalyuta", "bitcoin", "neyroşəbəkə", "kibertəhlükəsizlik"]

MOBIL = ("mobil telefon", "mobil tətbiq", "mobil rabitə", "mobil operator",
         "mobil cihaz", "mobil oyun")

AZ_ALPHABET = "a-zəğıöşüç"


def is_tech(*parts):
    blob = (" " + " ".join(str(p or "") for p in parts) + " ").lower()
    if any(m in blob for m in MOBIL):
        return True
    for kw in TECH_KW:
        if " " in kw or "-" in kw:
            if kw in blob:
                return True
        elif re.search(r"(?<![%s])%s(?![%s])" % (AZ_ALPHABET, re.escape(kw), AZ_ALPHABET),
                       blob):
            return True
    return False


def _local(el):
    return el.tag.split("}")[-1].lower()


def _child_text(el, names):
    for child in el:
        if _local(child) in names:
            if child.text and child.text.strip():
                return child.text.strip()
            for k, val in child.attrib.items():
                if k.split("}")[-1].lower() in ("href", "url"):
                    return val.strip()
    return ""


def _mk(kind, source, title, url, published="", **extra):
    txt, ts = parse_date(published)
    return {
        "kind": kind,
        "source": source,
        "title": clean(title),
        "url": (url or "").strip(),
        "published": txt,
        "published_ts": ts,
        "company": clean(extra.get("company")),
        "location": clean(extra.get("location")),
        "salary": clean(extra.get("salary")),
        "tags": clean(extra.get("tags")),
        "image": (extra.get("image") or "").strip(),
        "source_url": (extra.get("source_url") or home_for(source)).strip(),
        "uid": make_uid(kind, url or title),
    }



def _img_from(el):
    """RSS elementinden sekil URL-i cixarir (enclosure / media / img)."""
    for child in el.iter():
        tag = _local(child)
        if tag in ("enclosure", "content", "thumbnail", "image"):
            u = child.get("url") or child.get("href") or ""
            typ = (child.get("type") or "").lower()
            if u.startswith("http") and (not typ or "image" in typ):
                return u.strip()
    for child in el:
        if _local(child) in ("description", "encoded", "summary", "content"):
            txt = child.text or ""
            m = re.search(chr(60) + "img[^>]+src=" + chr(34) + "([^" + chr(34) + "]+)", txt)
            if m:
                return m.group(1).strip()
    return ""


def parse_rss(body, kind, source):
    out = []
    try:
        root = ET.fromstring(body.encode("utf-8"))
    except Exception:
        return out
    for el in root.iter():
        if _local(el) not in ("item", "entry"):
            continue
        title = _child_text(el, ("title",))
        link = _child_text(el, ("link", "guid", "id"))
        pub = _child_text(el, ("pubdate", "published", "updated", "date", "created"))
        if not title or not link:
            continue
        out.append(_mk(kind, source, title, link, pub, image=_img_from(el)))
    return out


def parse_google_news_az(body, kind, source):
    """Google News RSS: yalniz .az domenleri, kiril olmayan basliqlar."""
    out = []
    try:
        root = ET.fromstring(body.encode("utf-8"))
    except Exception:
        return out
    for item in root.iter("item"):
        title = clean(item.findtext("title"))
        link = clean(item.findtext("link"))
        pub = clean(item.findtext("pubDate"))
        src = item.find("source")
        dom = clean(src.get("url")) if src is not None else ""
        dom = re.sub(r"^https?://(www\.)?", "", dom or "").rstrip("/")
        if not (dom.endswith(".az") or ".az/" in dom):
            continue
        if title and " - " in title:
            head, _, tail = title.rpartition(" - ")
            if head and len(tail) < 40:
                title = head
        if len(title) < 15:
            continue
        if sum(1 for ch in title if "\u0400" <= ch <= "\u04FF") > max(3, len(title) * 0.25):
            continue
        out.append(_mk(kind, source, title, link, pub, company=dom))
    return out



def parse_hn(body, kind, source):
    out = []
    try:
        data = json.loads(body)
    except Exception:
        return out
    for h in data.get("hits", []):
        title = clean(h.get("title") or h.get("story_title") or "")
        if not title:
            continue
        url = h.get("url") or ("https://news.ycombinator.com/item?id=%s"
                               % h.get("objectID"))
        out.append(_mk(kind, source, title, url, h.get("created_at", ""),
                       tags="%s bal" % (h.get("points") or 0)))
    return out



# ---------------- MENBE REGISTRI ----------------
AZ_NEWS = [
    {"name": "Report.az", "url": "https://report.az/rss/", "max": 45},
    {"name": "APA", "url": "https://apa.az/rss", "max": 35},
    {"name": "Lent.az", "url": "https://lent.az/rss", "max": 40},
    {"name": "Media.az", "url": "https://media.az/rss", "max": 35},
    {"name": "Qafqazinfo", "url": "https://www.qafqazinfo.az/rss", "max": 30},
    {"name": "Sherg.az", "url": "https://sherg.az/rss", "max": 25},
    {"name": "Modern.az", "url": "https://modern.az/rss", "max": 20},
    {"name": "Trend.az", "url": "https://trend.az/rss", "max": 20},
]

TECH_NEWS = [
    {"name": "TechCrunch", "url": "https://techcrunch.com/feed/", "max": 15},
    {"name": "Ars Technica", "url": "https://arstechnica.com/feed/", "max": 15},
    {"name": "The Verge", "url": "https://www.theverge.com/rss/index.xml", "max": 12},
    {"name": "MIT Tech Review", "url": "https://www.technologyreview.com/feed/", "max": 10},
    {"name": "Engadget", "url": "https://www.engadget.com/rss.xml", "max": 12},
    {"name": "Lobsters", "url": "https://lobste.rs/rss", "max": 12},
    {"name": "HackerNoon", "url": "https://hackernoon.com/feed", "max": 10},
    {"name": "freeCodeCamp", "url": "https://www.freecodecamp.org/news/rss/", "max": 8},
]

LEARNING_QUERIES = ["təlim", "kurs", "ixtisasartırma"]


def _gnews_url(query, window="7d"):
    return ("https://news.google.com/rss/search?q="
            + urllib.parse.quote("%s when:%s" % (query, window))
            + "&hl=az&gl=AZ&ceid=AZ:az")



def fetch_all_sources(timeout=25, log=print, cfg=None, telemetry=None):
    """Butun menbeleri PARALEL cekir. Qaytarir: (items, errors)."""
    import concurrent.futures as cf

    cfg = cfg or load_config()

    def rss_src(src, kind, maxh):
        body = http_get(src["url"], timeout)
        return freshen(parse_rss(body, kind, src["name"]), maxh, src["max"])

    def gnews(q, window, kind, maxh, cap):
        body = http_get(_gnews_url(q, window), timeout)
        return freshen(parse_google_news_az(body, kind, "Google News"), maxh, cap)

    def hn(url, name):
        return freshen(parse_hn(http_get(url, timeout), "news_tech", name), 168, 25)

    plan = []
    errors = []
    for s in AZ_NEWS:
        plan.append(("az", s["name"], lambda s=s: rss_src(s, "news_az", 168)))

    if cfg.get("enable_google_news", False):
        for q in (cfg.get("news_queries_az") or [])[:5]:
            plan.append(("az", "GN:" + q, lambda q=q: gnews(q, "7d", "news_az", 168, 20)))
    else:
        log("  Google News    : deaktiv (huquqi sertler: yalniz sexsi feed)")

    for s in TECH_NEWS:
        plan.append(("tech", s["name"], lambda s=s: rss_src(s, "news_tech", 336)))
    plan.append(("tech", "HN", lambda: hn(
        "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=40", "Hacker News")))
    plan.append(("tech", "HNNew", lambda: hn(
        "https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=30", "HN New")))

    for bucket, label, fetcher in source_registry.build_plan(timeout, cfg, getter=http_get):
        plan.append((bucket, label, fetcher))

    # Vakansiyalar yalnız şirkətlərin öz rəsmi karyera portallarından
    log("  Is elani saytlari: deaktiv (yalniz sirket karyera sehifeleri)")
    for label, fetcher in company_sources.COMPANY_FETCHERS:
        plan.append(("company", label, lambda fetcher=fetcher: fetcher(timeout)))

    if cfg.get("enable_google_news", False):
        for q in LEARNING_QUERIES:
            plan.append(("learn", "Kurs:" + q, lambda q=q: gnews(q, "14d", "learning", 720, 20)))

    buckets = {"az": [], "tech": [], "company": [], "learn": []}

    def _execute(fn):
        import time as _time
        started_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        t0 = _time.perf_counter()
        try:
            result = fn() or []
            return {
                "ok": True,
                "items": result,
                "error": "",
                "error_type": "",
                "http_status": None,
                "started": started_at,
                "finished": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "duration_ms": int((_time.perf_counter() - t0) * 1000),
            }
        except Exception as exc:  # noqa: BLE001
            status = getattr(exc, "code", None)
            if status is None:
                response = getattr(exc, "response", None)
                status = getattr(response, "status_code", None)
            try:
                http_status = int(status) if status is not None else None
            except (TypeError, ValueError):
                http_status = None
            return {
                "ok": False,
                "items": [],
                "error": str(exc)[:200],
                "error_type": type(exc).__name__,
                "http_status": http_status,
                "started": started_at,
                "finished": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "duration_ms": int((_time.perf_counter() - t0) * 1000),
            }

    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        futs = {}
        for bucket, label, fn in plan:
            futs[ex.submit(_execute, fn)] = (bucket, label)
        for fut in cf.as_completed(futs):
            bucket, label = futs[fut]
            res = fut.result()
            if telemetry is not None:
                telemetry[label] = {
                    "source": label,
                    "ok": bool(res["ok"]),
                    "items_found": len(res["items"]),
                    "error": res["error"],
                    "http_status": res["http_status"],
                    "duration_ms": res["duration_ms"],
                    "started": res["started"],
                    "finished": res["finished"],
                }
            if not res["ok"]:
                errors.append("%s: %s %s" % (label, res["error_type"], res["error"][:80]))
                continue
            if res["items"]:
                buckets[bucket].extend(res["items"])

    items = []
    az_raw = dedupe(buckets["az"])
    az = news_filter.filter_news(
        az_raw, "news_az", per_source=10, limit=70,
        blacklist=cfg.get("blacklist_keywords") or [],
        boost_keywords=cfg.get("boost_keywords") or [],
    )
    items.extend(az)
    log("  AZ xeber       : %d (filtr: %d)" % (len(az), len(az_raw) - len(az)))

    # Eyni AZ xəbəri news_tech kimi təkrar əlavə edilmir (news_az/news_tech dublikatı yox).

    tech_raw = dedupe(buckets["tech"])
    tech = news_filter.filter_news(
        tech_raw, "news_tech", per_source=10, limit=60,
        blacklist=cfg.get("blacklist_keywords") or [],
        boost_keywords=cfg.get("boost_keywords") or [],
    )
    items.extend(tech)
    log("  Beynelxalq     : %d (filtr: %d)" % (len(tech), len(tech_raw) - len(tech)))

    company_jobs = dedupe(buckets["company"])
    items.extend(company_jobs)
    log("  Sirket vakansiyasi: %d" % len(company_jobs))

    learn = freshen(dedupe(buckets["learn"]), 720, 40)
    items.extend(learn)
    log("  Tehsil         : %d" % len(learn))

    try:
        catalogs = load_catalogs()
        items.extend(catalogs)
        log("  Kataloq        : %d" % len(catalogs))
    except Exception as e:
        errors.append("Kataloq: %s" % type(e).__name__)

    return items, errors

def load_catalogs():
    """data/learning.json ve data/places.json -> item formatina cevirir."""
    import os
    root = os.environ.get("PANEL_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = []
    spec = (("learning.json", "learning", "learning"), ("places.json", "places", "places"))
    for fname, kind, prefix in spec:
        path = os.path.join(root, "data", fname)
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue
        for row in data:
            name = clean(row.get("name", ""))
            if not name:
                continue
            out.append({
                "kind": kind,
                "source": clean(row.get("source", "")),
                "title": clean(row.get("title") or name),
                "url": (row.get("url") or "").strip(),
                "source_url": (row.get("url") or "").strip(),
                "published": "",
                "published_ts": 0,
                "company": clean(row.get("company") or name),
                "location": clean(row.get("location", "")),
                "salary": clean(row.get("price", "")),
                "tags": clean("%s|%s|%s" % (row.get("tags", ""), row.get("cert", ""),
                                            row.get("level", ""))),
                "score": int(row.get("score") or 0),
                "uid": make_uid(kind, prefix + "|" + name),
            })
    return out
