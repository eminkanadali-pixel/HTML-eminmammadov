# -*- coding: utf-8 -*-
"""Ortaq utilitlər: konfiq, HTTP, təmizləmə, tarix, dedupe, mənbə vəziyyəti.

Bu modul `sources.py`, `fetch_all.py`, `db.py` və digər alətlər tərəfindən
istifadə olunur. Şəbəkəyə çıxış yalnız `http_get` / `robots_allowed` ilədir.
"""
import hashlib
import html as _html
import json
import os
import re
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.robotparser import RobotFileParser

ROOT = os.environ.get("PANEL_HOME") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "data")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
SOURCE_STATE_PATH = os.path.join(DATA_DIR, "source_state.json")
SERVER_TOKEN_PATH = os.path.join(DATA_DIR, "server_token.txt")

UA_NAME = "SexsiKomekciPanel/2.1"
UA = {
    "User-Agent": UA_NAME + " (personal aggregator; local use)",
    "Accept-Language": "az,en;q=0.8",
}

DEFAULT_CONFIG = {
    "city": "",
    "job_keywords": ["python", "data", "frontend", "backend", "qa", "analyst",
                     "junior", "support", "devops", "design", "proqram"],
    "news_queries_az": ["texnologiya", "süni intellekt", "rəqəmsal",
                        "kibertəhlükəsizlik", "startup Azərbaycan", "mobil tətbiq"],
    "az_domains_only": True,
    "job_pages": 2,
    "max_news_az": 10,
    "max_news_global": 8,
    "max_jobs_az": 12,
    "max_jobs": 10,
    "timeout": 25,
    "enable_google_news": False,
    "blacklist_keywords": [],
    "boost_keywords": [],
    "source_min_interval_seconds": 1.0,
    "remotive_min_hours": 6,
    "job_max_age_days": 90,
    "content_max_age_days": 180,
    "public_exclude_kinds": ["places"],
    "public_excluded_sources": ["Google News", "Arbeitnow", "Remotive",
                                "WeWorkRemotely", "jobsearch.az"],
}

# Köhnə iş elanı aqreqatorları — artıq çəkilmir, bazadan təmizlənir
LEGACY_JOB_SOURCES = ("RemoteOK", "Arbeitnow", "Remotive", "Jobicy",
                      "WeWorkRemotely", "jobsearch.az")

SOURCE_HOME = {
    "RemoteOK": "https://remoteok.com/",
    "Arbeitnow": "https://www.arbeitnow.com/",
    "Remotive": "https://remotive.com/",
    "Jobicy": "https://jobicy.com/",
    "WeWorkRemotely": "https://weworkremotely.com/",
    "jobsearch.az": "https://www.jobsearch.az/",
    "Kapital Bank": "https://careers.bir.az/",
    "Azercell": "https://careers.digitalecosystem.az/Azercell/",
    "Xalq Bank": "https://www.xalqbank.az/",
    "PAŞA Bank": "https://careers.pashabank.az/",
    "Wolt": "https://careers.wolt.com/",
    "Hacker News": "https://news.ycombinator.com/",
    "HN New": "https://news.ycombinator.com/",
    "TechCrunch": "https://techcrunch.com/",
    "Ars Technica": "https://arstechnica.com/",
    "The Verge": "https://www.theverge.com/",
    "MIT Tech Review": "https://www.technologyreview.com/",
    "Engadget": "https://www.engadget.com/",
    "Lobsters": "https://lobste.rs/",
    "HackerNoon": "https://hackernoon.com/",
    "freeCodeCamp": "https://www.freecodecamp.org/",
    "Report.az": "https://report.az/",
    "APA": "https://apa.az/",
    "Lent.az": "https://lent.az/",
    "Media.az": "https://media.az/",
    "Qafqazinfo": "https://www.qafqazinfo.az/",
    "Sherg.az": "https://sherg.az/",
    "Modern.az": "https://modern.az/",
    "Trend.az": "https://trend.az/",
    "Google News": "https://news.google.com/",
}


def load_config(path=CONFIG_PATH):
    """Default konfiq + istifadəçi konfiqini birləşdirir."""
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update(data)
        except Exception:
            pass
    # Ayarlar səhifəsindən yazılan qara/üstünlük sözləri pipeline-a tətbiq olunur.
    try:
        is_default = os.path.normcase(os.path.abspath(path)) == os.path.normcase(
            os.path.abspath(CONFIG_PATH)
        )
        notify_path = os.path.join(DATA_DIR, "notify_config.json")
        if is_default and os.path.exists(notify_path):
            with open(notify_path, encoding="utf-8-sig") as handle:
                notify = json.load(handle)
            if isinstance(notify, dict):
                for key in ("blacklist_keywords", "boost_keywords"):
                    if isinstance(notify.get(key), list):
                        cfg[key] = notify[key]
    except Exception:
        pass
    return cfg


def clean(text):
    """HTML teqlərini silir, entity-ləri açır, boşluqları yığır."""
    if text is None:
        return ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(text))
    text = re.sub(r"<[^>]+>", " ", text)
    text = _html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def http_get(url, timeout=25, headers=None):
    h = dict(UA)
    h.update(headers or {})
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        charset = r.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, "replace")


def parse_date(value):
    """Müxtəlif tarix formatları -> (mətn, epoch)."""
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


def dedupe(items, key=None):
    seen, out = set(), []
    for it in items:
        if key is None:
            k = (it.get("url") or it.get("title") or "").lower()
        elif callable(key):
            k = str(key(it) or "").lower()
        else:
            k = (it.get(key) or "").lower()
        if not k or k in seen:
            continue
        seen.add(k)
        out.append(it)
    return out


TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "yclid", "mc_cid", "mc_eid", "ref", "ref_src",
}


def canonical_url(url):
    """URL-dən izləmə parametrlərini, fragmenti və artıq slash-ı silir."""
    raw = str(url or "").strip()
    if not raw:
        return ""
    try:
        parts = urllib.parse.urlsplit(raw)
    except ValueError:
        return raw.lower()
    query = [
        (k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
        if k.lower() not in TRACKING_PARAMS and not k.lower().startswith("utm_")
    ]
    path = parts.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit((
        parts.scheme.lower(),
        parts.netloc.lower(),
        path,
        urllib.parse.urlencode(query),
        "",
    ))


def normalize_title(title):
    """Başlığı müqayisə üçün normallaşdırır (kiçik hərf, durğu işarələri yox)."""
    text = clean(title or "").lower()
    text = re.sub(r"[^0-9a-zəğıöşüç]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


GENERIC_COMPANIES = {
    "ferdi isegoturen", "gizli", "confidential",
}


def _company_key(item):
    """Dublikat müqayisəsi üçün şirkət açarı (müxtəlif şirkətlər birləşməsin)."""
    company = normalize_title(item.get("company") or "")
    if company in GENERIC_COMPANIES:
        return ""
    return company


def dedupe_smart(items):
    """Eyni URL (kanonik) və ya eyni şirkət + oxşar başlıq tək-rarlarını atır.

    Müxtəlif şirkətlərin eyni adlı vəzifələri birləşdirilmir; xəbərlərdə
    şirkət boş olduğu üçün eyni başlıqlar fərqli mənbələrdə də təkrarlanmır.
    """
    from difflib import SequenceMatcher

    seen_urls, seen_titles, out = set(), set(), []
    fuzzy_by_group = {}
    for it in items:
        url = canonical_url(it.get("url"))
        norm = normalize_title(it.get("title"))
        kind = str(it.get("kind") or "")
        company_key = _company_key(it)
        title_key = (kind, company_key, norm)
        if url and url in seen_urls:
            continue
        if norm and title_key in seen_titles:
            continue
        duplicate = False
        if len(norm) >= 24:
            prefix = norm[:14]
            candidates = fuzzy_by_group.setdefault((kind, company_key, prefix), [])
            for other in candidates:
                if abs(len(other) - len(norm)) > max(8, len(norm) // 4):
                    continue
                if SequenceMatcher(None, other, norm).ratio() >= 0.93:
                    duplicate = True
                    break
            if duplicate:
                continue
            candidates.append(norm)
        if url:
            seen_urls.add(url)
        if norm:
            seen_titles.add(title_key)
        out.append(it)
    return out


def freshen(items, max_hours, cap=None):
    """Yalnız son max_hours saat içindəki elanlar (tarixsizlər qalır)."""
    now = datetime.now().timestamp()
    out = [it for it in items
           if not it.get("published_ts") or (now - it["published_ts"]) <= max_hours * 3600]
    out.sort(key=lambda x: x.get("published_ts") or 0, reverse=True)
    return out[:cap] if cap else out


def make_uid(kind, url):
    raw = "%s|%s" % (kind, (url or "").strip().lower())
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def now_iso():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def parse_int(value, default=0, minimum=None, maximum=None):
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    if minimum is not None:
        n = max(n, minimum)
    if maximum is not None:
        n = min(n, maximum)
    return n


def home_for(source):
    name = re.sub(r"\s*\(AZ\)$", "", str(source or "")).strip()
    return SOURCE_HOME.get(name, "")


_STATE_LOCK = threading.Lock()


def _state_load():
    if not os.path.exists(SOURCE_STATE_PATH):
        return {}
    try:
        with open(SOURCE_STATE_PATH, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def is_due(name, min_hours):
    """Mənbə son neçə saatda çağırılıb? (Remotive kimi limitlər üçün)."""
    if not min_hours or min_hours <= 0:
        return True
    last = (_state_load().get(name) or {}).get("last_fetch", "")
    if not last:
        return True
    try:
        dt = datetime.fromisoformat(last)
    except Exception:
        return True
    return (datetime.now() - dt).total_seconds() >= float(min_hours) * 3600


def mark_fetched(name, ok=True):
    with _STATE_LOCK:
        state = _state_load()
        state[name] = {"last_fetch": now_iso(), "ok": bool(ok)}
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = SOURCE_STATE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, SOURCE_STATE_PATH)


_ROBOTS_CACHE = {}


def robots_allowed(url, timeout=10):
    """robots.txt yoxlaması. Fetch alınmasa, ehtiyatlı olaraq False."""
    p = urllib.parse.urlparse(url)
    base = "%s://%s" % (p.scheme, p.netloc)
    rp = _ROBOTS_CACHE.get(base)
    if rp is None:
        try:
            body = http_get(base + "/robots.txt", timeout=timeout)
        except Exception:
            return False
        rp = RobotFileParser()
        rp.parse(body.splitlines())
        _ROBOTS_CACHE[base] = rp
    return rp.can_fetch(UA_NAME, url)
