# -*- coding: utf-8 -*-
"""Yüngül HTML DOM + CSS selektor subset (yeni dependency olmadan).

Dəstəklənən selektorlar: `tag`, `.class`, `#id`, `[attr]`, `[attr=value]`,
nəsillər (`div.jobs a`) və `,` ilə bir neçə alternativ.
"""
from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

GENERIC_TITLES = {
    "vakansiyalar", "vakansiya", "vacancies", "vacancy", "karyera", "career", "careers",
    "jobs", "job", "job search", "bütün vakansiyalar", "bütün vakansiyalar ilə tanış ol",
    "view open roles", "open roles", "komandamıza qoşulun", "müraciət et", "apply now",
    "elanlar", "qəbul", "admission", "admissions", "təcrübə proqramları",
    "karyera imkanları", "təcrübə imkanları", "iş mühiti", "read more", "learn more",
    "daha ətraflı", "ətraflı", "explore all jobs", "bax", "search jobs", "find a job",
    "how to apply", "working at", "skip to main content", "skip to content",
}
VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")

    def __init__(self, tag: str, attrs: dict[str, str] | None = None, parent: "Node | None" = None):
        self.tag = tag.lower()
        self.attrs = attrs or {}
        self.children: list[Node | str] = []
        self.parent = parent

    def get(self, name: str, default: str = "") -> str:
        return str(self.attrs.get(name.lower(), default) or default)

    def classes(self) -> list[str]:
        return [c for c in self.get("class").split() if c]

    def text(self) -> str:
        parts: list[str] = []

        def walk(node: Node) -> None:
            for child in node.children:
                if isinstance(child, str):
                    parts.append(child)
                elif child.tag not in ("script", "style", "noscript", "template"):
                    walk(child)

        walk(self)
        return re.sub(r"\s+", " ", " ".join(parts)).strip()

    def iter(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.iter()


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("document")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        node = Node(tag, {k.lower(): (v or "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)
        if tag.lower() not in VOID_TAGS:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        node = Node(tag, {k.lower(): (v or "") for k, v in attrs}, self.stack[-1])
        self.stack[-1].children.append(node)

    def handle_endtag(self, tag):
        tag = tag.lower()
        for idx in range(len(self.stack) - 1, 0, -1):
            if self.stack[idx].tag == tag:
                del self.stack[idx:]
                break

    def handle_data(self, data):
        if data:
            self.stack[-1].children.append(data)


def parse_dom(html: str) -> Node:
    builder = _Builder()
    try:
        builder.feed(html or "")
        builder.close()
    except Exception:
        pass
    return builder.root


def _matches_simple(node: Node, simple: str) -> bool:
    if node.tag == "document":
        return False
    s = simple.strip()
    if not s or s == "*":
        return True
    attr_filters = re.findall(r"\[([^\]]+)\]", s)
    s = re.sub(r"\[[^\]]+\]", "", s)
    tag_match = re.match(r"^[a-zA-Z][\w-]*", s)
    if tag_match and node.tag != tag_match.group(0).lower():
        return False
    classes = re.findall(r"\.([\w-]+)", s)
    for cls in classes:
        if cls not in node.classes():
            return False
    ids = re.findall(r"#([\w-]+)", s)
    for ident in ids:
        if node.get("id") != ident:
            return False
    for expr in attr_filters:
        if "=" in expr:
            key, _, val = expr.partition("=")
            val = val.strip().strip("'\"")
            if node.get(key.strip()) != val:
                return False
        elif not node.get(expr.strip()):
            # boş atribut da ola bilər; varlığını yoxlayırıq
            if expr.strip() not in node.attrs:
                return False
    return True


def _select_descendants(node: Node, chain: list[str]) -> list[Node]:
    if not chain:
        return []
    current = [node]
    for simple in chain:
        found: list[Node] = []
        for parent in current:
            for child in parent.iter():
                if child is parent:
                    continue
                if _matches_simple(child, simple):
                    found.append(child)
        current = found
        if not current:
            break
    # unikal, sıranı saxla
    seen: set[int] = set()
    out: list[Node] = []
    for item in current:
        if id(item) not in seen:
            seen.add(id(item))
            out.append(item)
    return out


def css_select(root: Node, selector: str) -> list[Node]:
    results: list[Node] = []
    for part in (selector or "").split(","):
        chain = part.strip().split()
        if not chain:
            continue
        results.extend(_select_descendants(root, chain))
    return results


def _first(node: Node, selector: str) -> Node | None:
    if not selector:
        return None
    found = css_select(node, selector)
    return found[0] if found else None


def extract_with_selectors(html: str, spec: dict) -> list[dict]:
    selectors = spec.get("selectors") or {}
    item_selector = selectors.get("item") or ""
    if not item_selector:
        return []
    root = parse_dom(html)
    items: list[dict] = []
    seen: set[str] = set()
    min_title = int(spec.get("min_title") or 3)
    max_rows = int(spec.get("max") or 100)
    for node in css_select(root, item_selector):
        title_node = _first(node, selectors.get("title", ""))
        title = title_node.text() if title_node else (node.text() if not selectors.get("title") else "")
        if not title or len(title) < min_title:
            continue
        if title.strip().lower() in GENERIC_TITLES or title.lower().startswith("http"):
            continue
        url_node = _first(node, selectors.get("url", ""))
        if url_node is None:
            for candidate in node.iter():
                if candidate.tag == "a" and candidate.get("href"):
                    url_node = candidate
                    break
        url = ""
        if url_node is not None:
            attr = spec.get("url_attr") or selectors.get("url_attr") or "href"
            url = url_node.get(attr)
        if not url:
            continue
        base = spec.get("url_base") or spec.get("url") or ""
        if row_base := spec.get("row_url_base"):
            base = row_base
        url = urljoin(base, url)
        if not url.startswith(("http://", "https://")):
            continue
        # eyni səhifənin anchor/fragment linkləri və siyahı kateqoriya linkləri item deyil
        page_parts = urlsplit(spec.get("url") or "")
        link_parts = urlsplit(url)
        if link_parts.fragment and link_parts.path.rstrip("/") == page_parts.path.rstrip("/"):
            continue
        if link_parts.path.rstrip("/") == page_parts.path.rstrip("/"):
            continue
        if str(spec.get("kind") or "").startswith("jobs"):
            if re.search(
                r"/(?:vacanc(?:y|ies)|jobs?|karyera|careers?|positions?)/?$",
                link_parts.path.rstrip("/") + "/",
                re.I,
            ) and not re.search(r"[?&](?:id|job|vacancy|position)=", url, re.I):
                continue
        pattern = spec.get("url_pattern") or ""
        if pattern and not re.search(pattern, url, flags=re.I):
            continue
        exclude_pattern = spec.get("exclude_url_pattern") or ""
        if exclude_pattern and re.search(exclude_pattern, url, flags=re.I):
            continue
        if url in seen:
            continue
        seen.add(url)

        def field(name: str) -> str:
            selector = selectors.get(name) or ""
            found = _first(node, selector)
            return found.text() if found else ""

        published = field("published")
        if not published and selectors.get("date_attr"):
            date_node = _first(node, selectors.get("date_attr"))
            if date_node:
                published = date_node.get("datetime") or date_node.text()
        items.append(
            {
                "title": title,
                "url": url,
                "company": field("company"),
                "location": field("location"),
                "salary": field("salary"),
                "published": published,
                "tags": field("tags"),
                "deadline": field("deadline"),
                "image": "",
            }
        )
        if len(items) >= max_rows:
            break
    return items


def extract_jsonld_jobs(html: str) -> list[dict]:
    """HTML-dən schema.org JobPosting JSON-LD-lərini çıxarır."""
    out: list[dict] = []
    for match in re.finditer(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html or "",
        flags=re.I | re.S,
    ):
        raw = match.group(1).strip()
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        stack = [data] if isinstance(data, (dict, list)) else []
        while stack:
            current = stack.pop()
            if isinstance(current, list):
                stack.extend(current)
                continue
            if not isinstance(current, dict):
                continue
            if "@graph" in current:
                stack.append(current["@graph"])
            typ = current.get("@type")
            types = typ if isinstance(typ, list) else [typ]
            if any(str(t).lower() == "jobposting" for t in types if t):
                title = str(current.get("title") or current.get("name") or "").strip()
                url = str(current.get("url") or current.get("identifier") or "").strip()
                org = current.get("hiringOrganization")
                company = ""
                if isinstance(org, dict):
                    company = str(org.get("name") or "")
                elif isinstance(org, str):
                    company = org
                loc = current.get("jobLocation")
                location = ""
                if isinstance(loc, list) and loc:
                    loc = loc[0]
                if isinstance(loc, dict):
                    addr = loc.get("address")
                    if isinstance(addr, dict):
                        location = " ".join(
                            str(addr.get(k) or "")
                            for k in ("addressLocality", "addressRegion", "addressCountry")
                            if addr.get(k)
                        )
                    else:
                        location = str(loc.get("name") or "")
                if title and url:
                    out.append(
                        {
                            "title": title,
                            "url": url,
                            "company": company,
                            "location": location,
                            "published": str(current.get("datePosted") or ""),
                            "deadline": str(current.get("validThrough") or ""),
                            "tags": str(current.get("employmentType") or ""),
                        }
                    )
            for value in current.values():
                if isinstance(value, (dict, list)):
                    stack.append(value)
    return out
