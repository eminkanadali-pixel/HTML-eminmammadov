# -*- coding: utf-8 -*-
"""Konfiqurasiyaya əsaslanan rəsmi mənbə registri və ümumi adapterlər.

Registr `data/sources.json` faylındadır. Hər mənbə üçün adapter:
  * rss  — RSS/Atom feed (ümumi parser)
  * json — JSON API (list_path + fields xəritəsi)
  * html — sadə HTML siyahı (item_regex + title_regex + url_regex)

Bu modul şəbəkəyə yalnız `common.http_get` vasitəsilə çıxır.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET

from common import DATA_DIR, UA_NAME, clean, http_get, load_config, make_uid, parse_date
from html_extract import extract_jsonld_jobs, extract_with_selectors

REGISTRY_PATH = os.path.join(DATA_DIR, "sources.json")
ADAPTERS = ("rss", "json", "html", "jsonld", "ats", "headless", "builtin")
KIND_BUCKETS = {
    "news_az": "az",
    "news_tech": "tech",
    "jobs_az": "company",
    "jobs_remote": "company",
    "learning": "learn",
}


HONEST_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 SexsiKomekciPanel/2.1"
)
POLITE_HEADERS = {
    "User-Agent": HONEST_BROWSER_UA,
    "Accept-Language": "az,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}
_ROBOTS_CACHE: dict[str, object] = {}
_POLITE_LOCK = threading.Lock()
_HOST_LOCKS: dict[str, threading.Lock] = {}
_HOST_LAST: dict[str, float] = {}


def _get(fetch, url: str, timeout: int) -> str:
    try:
        return fetch(url, timeout, headers=dict(POLITE_HEADERS))
    except TypeError:
        return fetch(url, timeout)


def _host_lock(host: str) -> threading.Lock:
    with _POLITE_LOCK:
        lock = _HOST_LOCKS.get(host)
        if lock is None:
            lock = threading.Lock()
            _HOST_LOCKS[host] = lock
        return lock


def robots_allowed(url: str, timeout: int = 8, getter=None) -> bool:
    """robots.txt yoxlaması; 404/410 = icazə, şəbəkə xətası = ehtiyatlı qadağa."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return False
    base = f"{parts.scheme}://{parts.netloc}"
    cached = _ROBOTS_CACHE.get(base)
    if cached is None:
        fetch = getter or http_get
        try:
            body = _get(fetch, base + "/robots.txt", min(timeout, 8))
        except urllib.error.HTTPError as exc:
            if exc.code in (404, 410):
                _ROBOTS_CACHE[base] = True
                return True
            _ROBOTS_CACHE[base] = False
            return False
        except Exception:  # noqa: BLE001 - robots alınmadısa ehtiyatlı yanaş
            _ROBOTS_CACHE[base] = False
            return False
        parser = RobotFileParser()
        parser.parse((body or "").splitlines())
        _ROBOTS_CACHE[base] = parser
        cached = parser
    if cached is True:
        return True
    if cached is False:
        return False
    return bool(cached.can_fetch(UA_NAME.split("/")[0], url))


def polite_get(url: str, timeout: int, getter=None, min_interval: float = 1.0) -> str:
    """robots.txt-ə hörmət edən və host başına sorğu aralığını saxlayan GET."""
    fetch = getter or http_get
    if not robots_allowed(url, timeout=timeout, getter=fetch):
        raise PermissionError(f"robots.txt qadağan edir: {url}")
    host = urllib.parse.urlsplit(url).netloc.lower()
    lock = _host_lock(host)
    with lock:
        now = time.monotonic()
        last = _HOST_LAST.get(host, 0.0)
        wait = float(min_interval or 0) - (now - last)
        if wait > 0:
            time.sleep(min(wait, 5.0))
        _HOST_LAST[host] = time.monotonic()
        return _get(fetch, url, timeout)


def _local(el: ET.Element) -> str:
    return el.tag.split("}")[-1].lower()


def _child_text(el: ET.Element, names: tuple[str, ...]) -> str:
    for child in el:
        if _local(child) in names:
            if child.text and child.text.strip():
                return child.text.strip()
            for key, value in child.attrib.items():
                if key.split("}")[-1].lower() in ("href", "url"):
                    return value.strip()
    return ""


def _img_from(el: ET.Element) -> str:
    for child in el.iter():
        tag = _local(child)
        if tag in ("enclosure", "content", "thumbnail", "image"):
            url = child.get("url") or child.get("href") or ""
            typ = (child.get("type") or "").lower()
            if url.startswith("http") and (not typ or "image" in typ):
                return url.strip()
    return ""


def _item(spec: dict, title: str, url: str, published: str = "", **extra) -> dict | None:
    title = clean(title)
    url = (url or "").strip()
    if not title or not url.startswith("http"):
        return None
    kind = spec["kind"]
    txt, ts = parse_date(published)
    source = spec["name"]
    home = spec.get("home") or spec.get("url")
    tags = extra.get("tags") or ""
    return {
        "kind": kind,
        "source": source,
        "title": title,
        "url": url,
        "published": txt,
        "published_ts": ts,
        "company": clean(extra.get("company") or spec.get("company")),
        "location": clean(extra.get("location")),
        "salary": clean(extra.get("salary")),
        "tags": clean(tags),
        "image": (extra.get("image") or "").strip(),
        "source_url": home,
        "deadline": clean(extra.get("deadline")),
        "uid": make_uid(kind, url),
    }


def parse_rss(body: str, spec: dict) -> list[dict]:
    out: list[dict] = []
    try:
        root = ET.fromstring((body or "").encode("utf-8"))
    except Exception:
        return out
    for el in root.iter():
        if _local(el) not in ("item", "entry"):
            continue
        title = _child_text(el, ("title",))
        link = _child_text(el, ("link", "guid", "id"))
        pub = _child_text(el, ("pubdate", "published", "updated", "date", "created"))
        row = _item(spec, title, link, pub, image=_img_from(el))
        if row:
            out.append(row)
    return out


def _dig(data: object, path: str) -> object:
    cur = data
    for part in [p for p in (path or "").split(".") if p]:
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return None
    return cur


def _field(row: dict, key: str) -> str:
    value = _dig(row, key) if key else ""
    if isinstance(value, (str, int, float)):
        return str(value)
    if isinstance(value, list) and value:
        first = value[0]
        if isinstance(first, dict):
            return str(first.get("name") or first.get("url") or "")
        return str(first)
    return ""


def parse_json(body: str, spec: dict) -> list[dict]:
    out: list[dict] = []
    try:
        data = json.loads(body or "")
    except Exception:
        return out
    rows = _dig(data, spec.get("list_path", ""))
    if not isinstance(rows, list):
        return out
    fields = spec.get("fields") or {}
    base_url = spec.get("url_base") or ""
    for raw in rows[: int(spec.get("max") or 100)]:
        if not isinstance(raw, dict):
            continue
        title = _field(raw, fields.get("title", "title"))
        template = spec.get("url_template") or ""
        if template:
            try:
                values = {str(k): _field(raw, str(k)) for k in raw.keys()}
                values["id"] = str(raw.get("id") or "")
                link = template.format(**values)
            except Exception:
                link = ""
        else:
            link = _field(raw, fields.get("url", "url"))
        if link.startswith("/") and base_url:
            link = base_url.rstrip("/") + link
        if not link.startswith("http") and base_url and fields.get("url"):
            link = base_url.rstrip("/") + "/" + link.lstrip("/")
        row = _item(
            spec,
            title,
            link,
            _field(raw, fields.get("published", "published")),
            company=_field(raw, fields.get("company", "")),
            location=_field(raw, fields.get("location", "")) or str(spec.get("default_location") or ""),
            salary=_field(raw, fields.get("salary", "")),
            tags=_field(raw, fields.get("tags", "")),
            image=_field(raw, fields.get("image", "")),
        )
        if row:
            out.append(row)
    return out


def parse_html(body: str, spec: dict) -> list[dict]:
    if spec.get("selectors"):
        raw_items = extract_with_selectors(body, spec)
        out: list[dict] = []
        for raw in raw_items:
            row = _item(
                spec,
                raw.get("title", ""),
                raw.get("url", ""),
                raw.get("published", ""),
                company=raw.get("company", ""),
                location=raw.get("location", ""),
                salary=raw.get("salary", ""),
                tags=raw.get("tags", ""),
                image=raw.get("image", ""),
                deadline=raw.get("deadline", ""),
            )
            if row:
                out.append(row)
        return out
    out = []
    item_re = spec.get("item_regex") or ""
    title_re = spec.get("title_regex") or r"<h[1-4][^>]*>(.*?)</h[1-4]>"
    url_re = spec.get("url_regex") or r'href=["\']([^"\']+)["\']'
    date_re = spec.get("date_regex") or ""
    base_url = spec.get("url_base") or ""
    if not item_re:
        return out
    try:
        blocks = re.findall(item_re, body or "", flags=re.I | re.S)
    except re.error:
        return out
    for block in blocks[: int(spec.get("max") or 100)]:
        text = block if isinstance(block, str) else " ".join(block)
        title_m = re.search(title_re, text, flags=re.I | re.S)
        url_m = re.search(url_re, text, flags=re.I | re.S)
        if not title_m or not url_m:
            continue
        link = clean(url_m.group(1))
        if link.startswith("/") and base_url:
            link = base_url.rstrip("/") + link
        pub = ""
        if date_re:
            date_m = re.search(date_re, text, flags=re.I | re.S)
            pub = clean(date_m.group(1)) if date_m else ""
        row = _item(spec, title_m.group(1), link, pub)
        if row:
            out.append(row)
    return out


def parse_jsonld(body: str, spec: dict) -> list[dict]:
    out: list[dict] = []
    for raw in extract_jsonld_jobs(body):
        row = _item(
            spec,
            raw.get("title", ""),
            raw.get("url", ""),
            raw.get("published", ""),
            company=raw.get("company", ""),
            location=raw.get("location", ""),
            deadline=raw.get("deadline", ""),
            tags=raw.get("tags", ""),
        )
        if row:
            out.append(row)
    return out


def parse_ats(body: str, spec: dict) -> list[dict]:
    provider = str(spec.get("provider") or "").lower()
    try:
        data = json.loads(body or "")
    except Exception:
        return []
    out: list[dict] = []
    rows: list[dict] = []

    def push(title: str, url: str, published: str = "", company: str = "", **extra) -> None:
        row = _item(spec, title, url, published, company=company, **extra)
        if row:
            out.append(row)

    if provider == "greenhouse":
        for job in data.get("jobs", []) if isinstance(data, dict) else []:
            loc = job.get("location") or {}
            push(
                str(job.get("title") or ""),
                str(job.get("absolute_url") or ""),
                str(job.get("updated_at") or job.get("first_published") or ""),
                location=loc.get("name", "") if isinstance(loc, dict) else str(loc),
                tags=", ".join(job.get("metadata") or []) if isinstance(job.get("metadata"), list) else "",
            )
    elif provider == "lever":
        for job in data if isinstance(data, list) else []:
            categories = job.get("categories") or {}
            push(
                str(job.get("text") or ""),
                str(job.get("hostedUrl") or job.get("applyUrl") or ""),
                str(job.get("createdAt") or ""),
                location=str(categories.get("location") or ""),
                tags=", ".join(str(v) for v in categories.values() if v),
            )
    elif provider == "smartrecruiters":
        content = data.get("content", []) if isinstance(data, dict) else []
        for job in content:
            loc = job.get("location") or {}
            company = job.get("company") or {}
            city = loc.get("city", "") if isinstance(loc, dict) else ""
            country = loc.get("country", "") if isinstance(loc, dict) else ""
            ref = job.get("ref") or ""
            push(
                str(job.get("name") or ""),
                str(ref if str(ref).startswith("http") else job.get("url") or ref),
                str(job.get("releasedDate") or ""),
                company=str(company.get("name") or "") if isinstance(company, dict) else "",
                location=", ".join(p for p in (city, country) if p),
            )
    elif provider == "workday":
        postings = data.get("jobPostings", []) if isinstance(data, dict) else []
        base = str(spec.get("url_base") or "").rstrip("/")
        for job in postings:
            path = str(job.get("externalPath") or "")
            push(
                str(job.get("title") or ""),
                str(job.get("externalUrl") or (base + path if path else "")),
                str(job.get("postedOn") or ""),
                location=str(job.get("locationsText") or ""),
                tags=str(job.get("jobReqId") or ""),
            )
    elif provider == "recruitee":
        for job in data.get("offers", []) if isinstance(data, dict) else []:
            push(
                str(job.get("title") or ""),
                str(job.get("careers_url") or job.get("url") or ""),
                str(job.get("published_at") or ""),
                location=str(job.get("location") or ""),
                tags=", ".join(job.get("tags") or []),
            )
    elif provider == "teamtailor":
        for job in data.get("jobs", []) if isinstance(data, dict) else []:
            push(
                str(job.get("title") or ""),
                str(job.get("url") or job.get("careersite_url") or ""),
                str(job.get("created_at") or ""),
                location=str(job.get("location") or ""),
            )
    elif provider == "personio":
        for job in data if isinstance(data, list) else []:
            push(
                str(job.get("name") or ""),
                str(job.get("url") or ""),
                "",
                location=str(job.get("office") or ""),
                tags=str(job.get("department") or ""),
            )
    return out


def parse_source(body: str, spec: dict) -> list[dict]:
    adapter = spec.get("adapter")
    if adapter == "rss":
        return parse_rss(body, spec)
    if adapter == "json":
        return parse_json(body, spec)
    if adapter == "html":
        return parse_html(body, spec)
    if adapter == "jsonld":
        return parse_jsonld(body, spec)
    if adapter == "ats":
        return parse_ats(body, spec)
    if adapter == "headless":
        if spec.get("render_mode") == "jsonld":
            return parse_jsonld(body, spec)
        html_spec = dict(spec)
        html_spec["adapter"] = "html"
        return parse_html(body, html_spec)
    raise ValueError(f"Naməlum adapter: {adapter}")


def validate_source_spec(spec: dict) -> dict:
    if not isinstance(spec, dict):
        raise ValueError("Mənbə obyekt olmalıdır")
    for key in ("id", "name", "url", "kind", "adapter"):
        if not str(spec.get(key) or "").strip():
            raise ValueError(f"Mənbədə '{key}' sahəsi çatışmır")
    if spec["adapter"] not in ADAPTERS:
        raise ValueError(f"Naməlum adapter: {spec['adapter']}")
    if not str(spec["url"]).startswith("http"):
        raise ValueError("url http(s) ilə başlamalıdır")
    if spec.get("adapter") == "html" and not (
        spec.get("item_regex") or spec.get("selectors")
    ):
        raise ValueError("html adapter üçün item_regex və ya selectors lazımdır")
    if spec.get("adapter") == "ats" and not spec.get("provider"):
        raise ValueError("ats adapter üçün provider lazımdır")
    if spec.get("adapter") == "headless" and not (
        spec.get("selectors") or spec.get("item_regex") or spec.get("render_mode") == "jsonld"
    ):
        raise ValueError("headless adapter üçün selectors, item_regex və ya render_mode lazımdır")
    return spec


def load_registry(path: str | None = None) -> list[dict]:
    target = path or os.environ.get("PANEL_SOURCES_PATH") or REGISTRY_PATH
    if not os.path.exists(target):
        return []
    try:
        with open(target, encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:
        return []
    rows = data.get("sources") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        return []
    out: list[dict] = []
    seen: set[str] = set()
    for spec in rows:
        try:
            validate_source_spec(spec)
        except ValueError:
            continue
        sid = str(spec["id"]).strip().lower()
        if sid in seen:
            continue
        seen.add(sid)
        out.append(spec)
    return out


def enabled_sources(registry: list[dict] | None = None) -> list[dict]:
    rows = registry if registry is not None else load_registry()
    return [spec for spec in rows if spec.get("enabled", True)]


def _location_allowed(item: dict, tokens: list[str]) -> bool:
    if not tokens:
        return True
    blob = " ".join(
        str(item.get(key) or "")
        for key in ("title", "location", "company")
    ).lower()
    return any(token.lower() in blob for token in tokens)


def _fetch_source(
    spec: dict, timeout: int, getter=None, min_interval: float = 1.0
) -> list[dict]:
    if spec.get("adapter") == "headless":
        if not robots_allowed(spec["url"], timeout=timeout, getter=getter or http_get):
            raise PermissionError(f"robots.txt qadağan edir: {spec['url']}")
        from headless import available, fetch_rendered

        if not available():
            raise RuntimeError("Headless Playwright mövcud deyil")
        rendered = fetch_rendered(spec["url"], max(int(timeout), 20))
        if not rendered.get("html"):
            raise RuntimeError(rendered.get("error") or "headless boş cavab")
        body = str(rendered.get("html") or "")
    else:
        body = polite_get(spec["url"], timeout, getter=getter, min_interval=min_interval)
    items = parse_source(body, spec)
    max_rows = int(spec.get("max") or 50)
    max_hours = float(spec.get("max_hours") or 0)
    if max_hours:
        import time as _time

        now = _time.time()
        items = [
            it
            for it in items
            if not it.get("published_ts") or (now - it["published_ts"]) <= max_hours * 3600
        ]
    location_filter = [str(t).strip() for t in (spec.get("location_filter") or []) if str(t).strip()]
    if location_filter:
        items = [it for it in items if _location_allowed(it, location_filter)]
    return items[:max_rows]


def build_plan(
    timeout: int,
    cfg: dict | None = None,
    registry: list[dict] | None = None,
    getter=None,
):
    """`fetch_all_sources` üçün (bucket, label, fetcher) planı qaytarır."""
    cfg = cfg or load_config()
    min_interval = float(cfg.get("source_min_interval_seconds", 1.0) or 0)
    sources = enabled_sources(registry)
    plan = []
    for spec in sources:
        if spec.get("adapter") == "builtin":
            continue
        if spec.get("requires_opt_in") and not cfg.get("enable_registry_sources", True):
            continue
        bucket = spec.get("bucket") or KIND_BUCKETS.get(spec["kind"], "az")
        label = spec["name"]
        plan.append(
            (
                bucket,
                label,
                lambda spec=spec: _fetch_source(
                    spec, timeout, getter, min_interval=min_interval
                ),
            )
        )
    return plan


def verify_registry(
    timeout: int = 15,
    log=print,
    registry: list[dict] | None = None,
    min_interval: float = 1.0,
) -> list[dict]:
    """Hər mənbəni real şəbəkədən yoxlayır və nəticə cədvəlini qaytarır."""
    import time as _time

    import concurrent.futures as cf

    rows = enabled_sources(registry)
    results: list[dict] = []

    def check(spec: dict) -> dict:
        started = _time.perf_counter()
        status = "ok"
        error = ""
        count = 0
        try:
            items = _fetch_source(spec, timeout, min_interval=min_interval)
            count = len(items)
            if count == 0:
                status = "empty"
        except Exception as exc:  # noqa: BLE001
            status = "error"
            error = str(exc)[:160]
        duration = int((_time.perf_counter() - started) * 1000)
        return {
            "id": spec["id"],
            "name": spec["name"],
            "url": spec["url"],
            "adapter": spec["adapter"],
            "status": status,
            "items": count,
            "duration_ms": duration,
            "error": error,
        }

    with cf.ThreadPoolExecutor(max_workers=10) as pool:
        futures = [pool.submit(check, spec) for spec in rows]
        for fut in futures:
            row = fut.result()
            results.append(row)
            log(
                f"[{row['status'].upper():5}] {row['name']}: {row['items']} element, {row['duration_ms']} ms"
                + (f" — {row['error']}" if row["error"] else "")
            )
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mənbə registri alətləri")
    sub = parser.add_subparsers(dest="cmd")
    verify = sub.add_parser("verify", help="Registrdəki mənbələri şəbəkədən yoxla")
    verify.add_argument("--timeout", type=int, default=15)
    verify.add_argument("--min-interval", type=float, default=1.0)
    verify.add_argument("--json", action="store_true")
    verify.add_argument("--report", default="")
    args = parser.parse_args(argv)
    if args.cmd == "verify":
        results = verify_registry(timeout=args.timeout, min_interval=args.min_interval)
        ok = sum(1 for row in results if row["status"] == "ok")
        print(f"Yekun: {ok}/{len(results)} mənbə işlək")
        if args.report:
            with open(args.report, "w", encoding="utf-8") as handle:
                json.dump(results, handle, ensure_ascii=False, indent=2)
        if args.json:
            print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0 if ok == len(results) else 1
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
