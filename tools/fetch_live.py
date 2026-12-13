# -*- coding: utf-8 -*-
"""
Canli melumatlari internetden cekib data/live.json faylina yazir.
Sonra make_panel_docx.py bu datani Word faylina yerlesdirir.

    python tools/fetch_live.py
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
LIVE_PATH = os.path.join(DATA_DIR, "live.json")
HISTORY_PATH = os.path.join(DATA_DIR, "history.jsonl")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept-Language": "az,en;q=0.8"}

DEFAULT_CONFIG = {
    "city": "",
    "job_keywords": ["python", "data", "frontend", "backend", "qa", "analyst",
                     "junior", "support", "devops", "design", "proqram"],
    "news_queries_az": ["texnologiya", "süni intellekt", "rəqəmsal", "kibertəhlükəsizlik",
                        "startup Azərbaycan", "mobil tətbiq"],
    "az_domains_only": True,
    "job_pages": 2,
    "max_news_az": 10,
    "max_news_global": 8,
    "max_jobs_az": 12,
    "max_jobs": 10,
    "timeout": 25,
}


def load_config():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)
        return dict(DEFAULT_CONFIG)
    with open(CONFIG_PATH, encoding="utf-8") as f:
        cfg = json.load(f)
    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg)
    return merged


def clean(text):
    """XML/Word ucun tehlukesiz metn: idareolunma simvollarini silir, bosluqlari yigir."""
    if not text:
        return ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(text))
    text = re.sub(r"\s+", " ", text).strip()
    return text


def http_get(url, timeout):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def dedupe(items, key="title"):
    seen, out = set(), []
    for it in items:
        k = (it.get(key) or "").lower()
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out


def looks_azerbaijani(text):
    """Rus dilinde (kiril) basliqlari ayirir - .az domeni olsa da rusdilli ola bilir."""
    if not text:
        return True
    cyrillic = sum(1 for ch in text if "\u0400" <= ch <= "\u04FF")
    return cyrillic < max(3, len(text) * 0.25)


def parse_rss(xml_text, limit, az_only=True):
    """Google News RSS -> [{title, source, link, published}]"""
    items = []
    try:
        root = ET.fromstring(xml_text.encode("utf-8"))
    except Exception:
        return items
    for item in root.iter("item"):
        title = clean(item.findtext("title"))
        link = clean(item.findtext("link"))
        pub = clean(item.findtext("pubDate"))
        src = item.find("source")
        source = clean(src.text) if src is not None else "Google News"
        domain = clean(src.get("url")) if src is not None else ""
        domain = re.sub(r"^https?://(www\.)?", "", domain or "").rstrip("/")
        if az_only and not (domain.endswith(".az") or ".az/" in domain):
            continue
        if not title:
            continue
        if " - " in title:
            head, _, maybe_src = title.rpartition(" - ")
            if head and maybe_src and len(maybe_src) < 40:
                title = head
                if source == "Google News":
                    source = maybe_src
        if len(title) < 15:
            continue
        if az_only and not looks_azerbaijani(title):
            continue
        items.append({"title": title, "source": source or domain,
                      "link": link, "published": pub})
        if len(items) >= limit:
            break
    return items


def fetch_google_news(queries, limit, timeout, az_only=True):
    out, errors = [], []
    for q in queries:
        url = ("https://news.google.com/rss/search?q="
               + urllib.parse.quote(q) + "&hl=az&gl=AZ&ceid=AZ:az")
        try:
            out.extend(parse_rss(http_get(url, timeout), limit, az_only))
        except Exception as e:
            errors.append("Google News (%s): %s" % (q, type(e).__name__))
    return out, errors


# ---------- Yerli vakansiyalar: jobsearch.az ----------
def _strip_tags(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = (s.replace("&nbsp;", " ").replace("&amp;", "&")
          .replace("&quot;", '"').replace("&#39;", "'"))
    return re.sub(r"\s+", " ", s).strip()


def fetch_jobsearch_az(pages, limit, timeout):
    """jobsearch.az siyahisindan vakansiya basliqlarini cixarir."""
    out, errors = [], []
    block_re = re.compile(
        r'<a href="(/vacancies/[^"#]+)"\s+class="list__item__text d-block"[^>]*>(.*?)</a>(.{0,900})',
        re.S)
    for page in range(1, max(1, pages) + 1):
        url = "https://www.jobsearch.az/vacancies" + ("?page=%d" % page if page > 1 else "")
        try:
            html = http_get(url, timeout)
        except Exception as e:
            errors.append("jobsearch.az: %s" % type(e).__name__)
            break
        for href, body, tail in block_re.findall(html):
            m = re.search(r"<h3[^>]*>(.*?)</h3>", body, re.S)
            title = _strip_tags(m.group(1)) if m else _strip_tags(body)
            company = _strip_tags(re.sub(r"<h3.*?</h3>", " ", body, flags=re.S))
            when = ""
            dm = re.search(r"(Bu gün|Dünən|\d{2}\.\d{2}\.\d{4})", tail)
            if dm:
                when = dm.group(1)
            if not title:
                continue
            out.append({
                "title": clean(title),
                "company": clean(company) or "—",
                "date": when,
                "url": "https://www.jobsearch.az" + href,
            })
            if len(out) >= limit:
                return dedupe(out), errors
    return dedupe(out), errors


def fetch_remotive(keywords, limit, timeout):
    jobs, errors = [], []
    urls = ["https://remotive.com/api/remote-jobs?category=software-dev&limit=100",
            "https://remotive.com/api/remote-jobs?limit=200"]
    for url in urls:
        try:
            jobs = json.loads(http_get(url, timeout)).get("jobs", [])
            if jobs:
                break
        except Exception as e:
            errors.append("Remotive: %s" % type(e).__name__)
    if not jobs:
        return [], errors

    def score(job):
        blob = (str(job.get("title", "")) + " " + str(job.get("category", ""))).lower()
        return sum(1 for k in keywords if k.lower() in blob)

    scored = [j for j in jobs if score(j) > 0]
    scored.sort(key=lambda j: str(j.get("publication_date", "")), reverse=True)
    picked = scored[:limit] or jobs[:limit]

    out = []
    for j in picked:
        out.append({
            "title": clean(j.get("title")),
            "company": clean(j.get("company_name")),
            "location": clean(j.get("candidate_required_location")),
            "salary": clean(j.get("salary")) or "göstərilməyib",
            "url": clean(j.get("url")),
            "date": clean(j.get("publication_date", ""))[:10],
        })
    return out, errors


def _fmt_date(value):
    """Epoch timestamp ve ya ISO tarixi -> YYYY-MM-DD."""
    v = str(value or "")
    if v.isdigit():
        try:
            return datetime.fromtimestamp(int(v)).strftime("%Y-%m-%d")
        except Exception:
            return ""
    return v[:10]


def fetch_remoteok(limit, timeout, keywords=None):
    """RemoteOK - tech remote elanlari (API acigdir)."""
    try:
        d = json.loads(http_get("https://remoteok.com/api", timeout))
    except Exception as e:
        return [], ["RemoteOK: %s" % type(e).__name__]

    jobs = [x for x in d if isinstance(x, dict) and x.get("position")]
    kws = [k.lower() for k in (keywords or [])]

    def score(j):
        blob = (str(j.get("position", "")) + " " + " ".join(j.get("tags") or [])).lower()
        return sum(1 for k in kws if k in blob)

    tech = [j for j in jobs if score(j) > 0]
    tech.sort(key=lambda j: int(j.get("epoch") or 0), reverse=True)
    picked = (tech or jobs)[:limit]

    out = []
    for j in picked:
        smin, smax = j.get("salary_min") or 0, j.get("salary_max") or 0
        salary = ("$%sK - $%sK" % (int(smin // 1000), int(smax // 1000))
                  if smin and smax else "göstərilməyib")
        out.append({
            "title": clean(j.get("position")),
            "company": clean(j.get("company")),
            "location": clean(j.get("location")) or "Remote",
            "salary": salary,
            "url": clean(j.get("url")),
            "date": _fmt_date(j.get("epoch")),
            "tags": ", ".join(clean(t) for t in (j.get("tags") or [])[:3]),
        })
    return out, []


def fetch_arbeitnow(limit, timeout, keywords=None, pages=1):
    """Arbeitnow (Avropa/remote) - visa sponsorship ve remote elanlari."""
    all_jobs, errors = [], []
    for page in range(1, max(1, pages) + 1):
        try:
            d = json.loads(http_get(
                "https://www.arbeitnow.com/api/job-board-api?page=%d" % page, timeout))
            all_jobs.extend(d.get("data", []))
        except Exception as e:
            errors.append("Arbeitnow: %s" % type(e).__name__)
            break
    jobs = all_jobs
    if not jobs:
        return [], errors

    kws = [k.lower() for k in (keywords or [])]

    def score(j):
        blob = (str(j.get("title", "")) + " " + " ".join(j.get("tags") or [])).lower()
        return sum(1 for k in kws if k in blob)

    pool = [j for j in jobs if j.get("remote")] or jobs
    tech = [j for j in pool if score(j) > 0]
    picked = (tech or pool)[:limit]
    out = []
    for j in picked:
        out.append({
            "title": clean(j.get("title")),
            "company": clean(j.get("company_name")),
            "location": clean(j.get("location")) or "Remote",
            "salary": "göstərilməyib",
            "url": clean(j.get("url")),
            "date": _fmt_date(j.get("created_at")),
            "tags": ", ".join(clean(t) for t in (j.get("tags") or [])[:3]),
        })
    return out, errors


def fetch_hackernews(limit, timeout):
    try:
        url = ("https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=%d"
               % limit)
        d = json.loads(http_get(url, timeout))
        out = []
        for h in d.get("hits", [])[:limit]:
            out.append({
                "title": clean(h.get("title")),
                "source": "Hacker News",
                "points": h.get("points") or 0,
                "link": clean(h.get("url") or
                              ("https://news.ycombinator.com/item?id=%s" % h.get("objectID"))),
            })
        return out, []
    except Exception as e:
        return [], ["Hacker News: %s" % type(e).__name__]


def _load_prev():
    """Evvelki live.json - yeni elanlari ayird etmek ucun."""
    if not os.path.exists(LIVE_PATH):
        return {}
    try:
        with open(LIVE_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _mark_new(items, prev_urls, url_key):
    for it in items:
        it["is_new"] = (it.get(url_key) or "") not in prev_urls
    return items


def _score(items, kws):
    for it in items:
        blob = (str(it.get("title", "")) + " " + str(it.get("tags", "")) + " "
                + str(it.get("company", ""))).lower()
        it["score"] = sum(1 for k in kws if k in blob)
    return items


def _append_history(live, new_total):
    """30 gunluk statistika jurnali."""
    try:
        with open(HISTORY_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "at": live["generated_at"],
                "new": new_total,
                "counts": {
                    "news_az": len(live["news_az"]),
                    "news_global": len(live["news_global"]),
                    "jobs_az": len(live["jobs_az"]),
                    "jobs_remote": len(live["jobs_remote"]),
                },
            }, ensure_ascii=False) + "\n")
        # son 400 setirden coxsa, kohne setirleri at
        with open(HISTORY_PATH, encoding="utf-8") as f:
            lines = f.readlines()
        if len(lines) > 400:
            with open(HISTORY_PATH, "w", encoding="utf-8") as f:
                f.writelines(lines[-400:])
    except Exception:
        pass


def main():
    cfg = load_config()
    t = int(cfg.get("timeout", 25))
    errors = []

    news_az, e = fetch_google_news(cfg["news_queries_az"], int(cfg["max_news_az"]), t,
                                   bool(cfg.get("az_domains_only", True)))
    errors += e
    news_global, e = fetch_hackernews(int(cfg["max_news_global"]), t)
    errors += e
    jobs_az, e = fetch_jobsearch_az(int(cfg.get("job_pages", 2)),
                                    int(cfg.get("max_jobs_az", 12)), t)
    errors += e
    jobs_remote, e = fetch_remotive(cfg["job_keywords"], int(cfg["max_jobs"]), t)
    errors += e
    jobs_ok, e = fetch_remoteok(int(cfg["max_jobs"]), t, cfg["job_keywords"])
    errors += e
    jobs_eu, e = fetch_arbeitnow(int(cfg["max_jobs"]), t, cfg["job_keywords"],
                                 pages=int(cfg.get("job_pages", 2)))
    errors += e
    jobs_remote = dedupe(jobs_ok + jobs_eu + jobs_remote)
    kws = [k.lower() for k in cfg["job_keywords"]]

    def kw_score(j):
        blob = (str(j.get("title", "")) + " " + str(j.get("tags", "")) + " "
                + str(j.get("company", ""))).lower()
        return sum(1 for k in kws if k in blob)

    jobs_remote.sort(key=lambda j: (kw_score(j), str(j.get("date", ""))), reverse=True)
    jobs_remote = jobs_remote[:int(cfg["max_jobs"])]

    # --- yeni elanlari isarele + uygunluq bali ---
    prev = _load_prev()
    prev_urls = set()
    for key, url_key in (("news_az", "link"), ("news_global", "link"),
                         ("jobs_az", "url"), ("jobs_remote", "url")):
        for it in (prev.get(key) or []):
            u = it.get(url_key)
            if u:
                prev_urls.add(u)

    news_az = _mark_new(dedupe(news_az)[:int(cfg["max_news_az"])], prev_urls, "link")
    news_global = _mark_new(dedupe(news_global)[:int(cfg["max_news_global"])],
                            prev_urls, "link")
    jobs_az = _score(_mark_new(dedupe(jobs_az)[:int(cfg.get("max_jobs_az", 12))],
                               prev_urls, "url"), kws)
    jobs_remote = _score(_mark_new(jobs_remote, prev_urls, "url"), kws)
    jobs_az.sort(key=lambda j: (j.get("score", 0), j.get("date", "")), reverse=True)

    new_total = sum(1 for grp in (news_az, news_global, jobs_az, jobs_remote)
                    for it in grp if it.get("is_new"))

    live = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "city": cfg.get("city", ""),
        "new_count": new_total,
        "news_az": news_az,
        "news_global": news_global,
        "jobs_az": jobs_az,
        "jobs_remote": jobs_remote,
        "errors": errors,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(LIVE_PATH, "w", encoding="utf-8") as f:
        json.dump(live, f, ensure_ascii=False, indent=2)
    _append_history(live, new_total)

    print("OK -> data/live.json")
    print("  xeber (AZ)    :", len(live["news_az"]))
    print("  xeber (EN)    :", len(live["news_global"]))
    print("  vakansiya (AZ):", len(live["jobs_az"]))
    print("  remote is     :", len(live["jobs_remote"]))
    print("  YENI elan     :", new_total)
    if errors:
        print("  xetilar       :", "; ".join(errors))
    return 0


if __name__ == "__main__":
    sys.exit(main())
