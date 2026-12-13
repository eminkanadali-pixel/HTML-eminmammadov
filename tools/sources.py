# -*- coding: utf-8 -*-
"""
Menbe registri ve parser-ler.
kind: news_az | news_tech | jobs_az | jobs_remote | learning
"""
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from db import make_uid

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "az,en;q=0.8"}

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


def clean(text):
    if not text:
        return ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&quot;", '"'),
                 ("&#39;", "'"), ("&lt;", "<"), ("&gt;", ">")):
        text = text.replace(a, b)
    return re.sub(r"\s+", " ", text).strip()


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


def http_get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def parse_date(value):
    """Muxtelif tarix formatlari -> (metn, epoch)."""
    v = (value or "").strip()
    if not v:
        return "", 0
    try:
        dt = parsedate_to_datetime(v)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone().strftime("%Y-%m-%d %H:%M"), int(dt.timestamp())
    except Exception:
        pass
    try:
        dt = datetime.fromisoformat(v.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone().strftime("%Y-%m-%d %H:%M"), int(dt.timestamp())
    except Exception:
        pass
    if v.isdigit():
        ts = int(v)
        if ts > 10 ** 12:
            ts //= 1000
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M"), ts
    return v[:19], 0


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



def parse_jobicy(body, kind, source):
    out = []
    try:
        data = json.loads(body)
    except Exception:
        return out
    for j in data.get("jobs", []):
        lo, hi = j.get("annualSalaryMin"), j.get("annualSalaryMax")
        salary = ""
        if lo or hi:
            salary = "%s-%s %s" % (lo or "", hi or "", j.get("salaryCurrency") or "")
        out.append(_mk(kind, source, j.get("jobTitle", ""), j.get("url", ""),
                       j.get("pubDate", ""), company=j.get("companyName"),
                       location=j.get("jobGeo"), salary=salary.strip(" -"),
                       tags=", ".join(j.get("jobIndustry") or [])))
    return out


def parse_remoteok(body, kind, source):
    out = []
    try:
        data = json.loads(body)
    except Exception:
        return out
    if not isinstance(data, list):
        return out
    for j in data:
        if not isinstance(j, dict) or not j.get("position"):
            continue
        smin, smax = j.get("salary_min") or 0, j.get("salary_max") or 0
        salary = ("$%sK-$%sK" % (int(smin // 1000), int(smax // 1000))
                  if smin and smax else "")
        out.append(_mk(kind, source, j.get("position", ""), j.get("url", ""),
                       str(j.get("epoch") or ""), company=j.get("company"),
                       location=j.get("location"), salary=salary,
                       tags=", ".join(j.get("tags") or [])[:80]))
    return out


def parse_arbeitnow(body, kind, source):
    out = []
    try:
        data = json.loads(body)
    except Exception:
        return out
    for j in data.get("data", []):
        out.append(_mk(kind, source, j.get("title", ""), j.get("url", ""),
                       str(j.get("created_at") or ""), company=j.get("company_name"),
                       location=("Remote" if j.get("remote") else j.get("location", "")),
                       tags=", ".join(j.get("tags") or [])[:80]))
    return out


def parse_remotive(body, kind, source):
    out = []
    try:
        data = json.loads(body)
    except Exception:
        return out
    for j in data.get("jobs", []):
        out.append(_mk(kind, source, j.get("title", ""), j.get("url", ""),
                       j.get("publication_date", ""), company=j.get("company_name"),
                       location=j.get("candidate_required_location"),
                       salary=j.get("salary", ""), tags=j.get("category", "")))
    return out


def parse_jobsearch(body, kind, source):
    """jobsearch.az - server-side HTML."""
    out = []
    block_re = re.compile(
        r'<a href="(/vacancies/[^"#]+)"\s+class="list__item__text d-block"[^>]*>'
        r'(.*?)</a>(.{0,900})', re.S)
    for href, inner, tail in block_re.findall(body):
        m = re.search(r"<h3[^>]*>(.*?)</h3>", inner, re.S)
        title = clean(m.group(1)) if m else clean(inner)
        company = clean(re.sub(r"<h3.*?</h3>", " ", inner, flags=re.S))
        when = ""
        dm = re.search(r"(Bu gün|Dünən|\d{2}\.\d{2}\.\d{4})", tail)
        if dm:
            when = dm.group(1)
        if title:
            out.append(_mk(kind, source, title, "https://www.jobsearch.az" + href,
                           when, company=company or "-"))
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

REMOTE_JOBS = [
    {"name": "RemoteOK", "type": "remoteok", "url": "https://remoteok.com/api", "max": 45},
    {"name": "Arbeitnow", "type": "arbeitnow",
     "url": "https://www.arbeitnow.com/api/job-board-api?page=%d", "pages": 3, "max": 60},
    {"name": "Remotive", "type": "remotive",
     "url": "https://remotive.com/api/remote-jobs?limit=200", "max": 30},
    {"name": "Jobicy", "type": "jobicy",
     "url": "https://jobicy.com/api/v2/remote-jobs?count=50", "max": 40},
    {"name": "WeWorkRemotely", "type": "rss",
     "url": "https://weworkremotely.com/categories/remote-programming-jobs.rss", "max": 25},
]

LEARNING_QUERIES = ["təlim", "kurs", "ixtisasartırma"]

GNEWS_PARSER = {"type": "gnews_az"}


def dedupe(items):
    seen, out = set(), []
    for it in items:
        key = (it.get("url") or it.get("title") or "").lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def freshen(items, max_hours, cap=None):
    """Yalniz son max_hours saat icindeki elanlar (tarixsizler qalir)."""
    now = datetime.now().timestamp()
    out = [it for it in items
           if not it.get("published_ts") or (now - it["published_ts"]) <= max_hours * 3600]
    out.sort(key=lambda x: x.get("published_ts") or 0, reverse=True)
    return out[:cap] if cap else out


def _gnews_url(query, window="7d"):
    return ("https://news.google.com/rss/search?q="
            + urllib.parse.quote("%s when:%s" % (query, window))
            + "&hl=az&gl=AZ&ceid=AZ:az")



def fetch_all_sources(timeout=25, log=print):
    """Butun menbeleri PARALEL cekir. Qaytarir: (items, errors)."""
    import concurrent.futures as cf

    def rss_src(src, kind, maxh):
        body = http_get(src["url"], timeout)
        return freshen(parse_rss(body, kind, src["name"]), maxh, src["max"])

    def gnews(q, window, kind, maxh, cap):
        body = http_get(_gnews_url(q, window), timeout)
        return freshen(parse_google_news_az(body, kind, "Google News"), maxh, cap)

    def hn(url, name):
        return freshen(parse_hn(http_get(url, timeout), "news_tech", name), 168, 25)

    def remote(src):
        typ = src.get("type", "rss")
        if typ == "arbeitnow":
            out = []
            for p in range(1, int(src.get("pages", 1)) + 1):
                out.extend(parse_arbeitnow(http_get(src["url"] % p, timeout),
                                           "jobs_remote", src["name"])[:src["max"] // 3])
            return out
        parser = {"remoteok": parse_remoteok, "remotive": parse_remotive,
                  "jobicy": parse_jobicy}.get(typ, parse_rss)
        body = http_get(src["url"], timeout)
        return freshen(parser(body, "jobs_remote", src["name"]), 720, src["max"])

    def jobsearch(page):
        url = "https://www.jobsearch.az/vacancies" + ("?page=%d" % page if page > 1 else "")
        return parse_jobsearch(http_get(url, timeout), "jobs_az", "jobsearch.az")

    plan = []
    for s in AZ_NEWS:
        plan.append(("az", s["name"], lambda s=s: rss_src(s, "news_az", 168)))
    for q in ("texnologiya", "süni intellekt", "rəqəmsal", "startap", "mobil tətbiq"):
        plan.append(("az", "GN:" + q, lambda q=q: gnews(q, "7d", "news_az", 168, 20)))
    for s in TECH_NEWS:
        plan.append(("tech", s["name"], lambda s=s: rss_src(s, "news_tech", 336)))
    plan.append(("tech", "HN", lambda: hn(
        "https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=40", "Hacker News")))
    plan.append(("tech", "HNNew", lambda: hn(
        "https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=30", "HN New")))
    for p in (1, 2, 3):
        plan.append(("jobs_az", "jobsearch s%d" % p, lambda p=p: jobsearch(p)))
    for s in REMOTE_JOBS:
        plan.append(("jobs", s["name"], lambda s=s: remote(s)))
    for q in LEARNING_QUERIES:
        plan.append(("learn", "Kurs:" + q, lambda q=q: gnews(q, "14d", "learning", 720, 20)))

    buckets = {"az": [], "tech": [], "jobs_az": [], "jobs": [], "learn": []}
    errors = []
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        futs = {}
        for bucket, label, fn in plan:
            futs[ex.submit(fn)] = (bucket, label)
        for fut in cf.as_completed(futs):
            bucket, label = futs[fut]
            try:
                res = fut.result()
            except Exception as e:
                errors.append("%s: %s" % (label, type(e).__name__))
                continue
            if res:
                buckets[bucket].extend(res)

    items = []
    az = dedupe(buckets["az"])
    items.extend(az)
    log("  AZ xeber       : %d" % len(az))

    tech_az = []
    for it in az:
        if is_tech(it["title"]):
            copy = dict(it)
            copy["kind"] = "news_tech"
            copy["uid"] = make_uid("news_tech", it["url"])
            copy["source"] = it["source"] + " (AZ)"
            tech_az.append(copy)
    items.extend(tech_az)
    log("  AZ texno       : %d" % len(tech_az))

    tech = dedupe(buckets["tech"])
    items.extend(tech)
    log("  Beynelxalq     : %d" % len(tech))

    jobs_az = dedupe(buckets["jobs_az"])
    items.extend(jobs_az)
    log("  Yerli vakansiya: %d" % len(jobs_az))

    jobs = dedupe(buckets["jobs"])
    items.extend(jobs)
    log("  Remote is      : %d" % len(jobs))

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
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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

