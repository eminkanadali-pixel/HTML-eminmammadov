# -*- coding: utf-8 -*-
"""Playwright (Node) əsaslı headless fetch və XHR kəşfi.

Heavy dependency Python tərəfə əlavə edilmir; mövcud frontend Playwright
quraşdırması `node` vasitəsilə işlədilir. Node/Playwright yoxdursa xəta
qaytarır və pipeline digər mənbələri yavaşlatmır.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPT = os.path.join(_ROOT, "tools", "headless_fetch.js")
_NODE_MODULES = os.path.join(_ROOT, "panel-app", "frontend", "node_modules")


def available() -> bool:
    return bool(shutil.which("node")) and os.path.exists(_SCRIPT) and os.path.isdir(_NODE_MODULES)


def fetch_rendered(url: str, timeout: int = 25) -> dict:
    """Səhifəni real brauzerdə açır, render olunmuş HTML və XHR JSON-ları qaytarır."""
    node = shutil.which("node")
    if not node:
        return {"html": "", "title": "", "xhr": [], "error": "node tapılmadı"}
    if not os.path.isdir(_NODE_MODULES):
        return {"html": "", "title": "", "xhr": [], "error": "Playwright node_modules tapılmadı"}
    env = dict(os.environ)
    existing = env.get("NODE_PATH", "")
    env["NODE_PATH"] = _NODE_MODULES + (os.pathsep + existing if existing else "")
    try:
        proc = subprocess.run(
            [node, _SCRIPT, url, str(max(8, int(timeout)))],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=max(15, int(timeout) + 15),
            env=env,
            cwd=_ROOT,
        )
    except subprocess.TimeoutExpired:
        return {"html": "", "title": "", "xhr": [], "error": "headless timeout"}
    except Exception as exc:  # noqa: BLE001
        return {"html": "", "title": "", "xhr": [], "error": str(exc)[:160]}
    raw = (proc.stdout or "").strip()
    if not raw:
        return {
            "html": "",
            "title": "",
            "xhr": [],
            "error": (proc.stderr or "headless boş cavab")[:160],
        }
    try:
        data = json.loads(raw)
    except ValueError:
        return {"html": "", "title": "", "xhr": [], "error": "headless JSON xətası"}
    if not isinstance(data, dict):
        return {"html": "", "title": "", "xhr": [], "error": "headless cavabı düzgün deyil"}
    return data
