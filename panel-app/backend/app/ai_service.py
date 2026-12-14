"""Lokal AI köməkçisi — Ollama (offline, pulsuz).

Funksiyalar:
  status()          — Ollama və modellərin vəziyyəti
  analyze(data)     — elan/vakansiya üçün xülasə və ya müraciət mətni
  digest(hours, ...) — son elanların qısa gündəlik xülasəsi

Cavablar `panel-app/data/app.db` içindəki `ai_cache` cədvəlində keşlənir.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time

import httpx

from .db.connection import state_db_path
from .errors import ApiError
from .services import items as items_service

DEFAULT_HOST = "http://127.0.0.1:11434"
DEFAULT_MODEL = "qwen2.5:3b"
MODEL_PREFERENCE = (
    "qwen2.5:3b",
    "qwen2.5:1.5b",
    "llama3.2:3b",
    "gemma3:4b",
    "qwen2.5-coder:3b",
    "qwen2.5-coder:1.5b",
)
AI_TIMEOUT = 120.0
NUM_CTX = 2048
NUM_PREDICT = 220
DIGEST_LIMIT = 12
CACHE_VERSION = 3
SYSTEM_PROMPT = (
    "Sən karyera köməkçisisən. Qısa, sadə və yalnız verilən məlumata əsaslanan cavab ver. "
    "Rəqəm, maaş, tarix və ya təcrübə uydurma."
)


def ollama_host() -> str:
    raw = os.environ.get("OLLAMA_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
    if not raw.startswith(("http://", "https://")):
        raw = "http://" + raw
    return raw.rstrip("/")


def preferred_model() -> str:
    return os.environ.get("PANEL_AI_MODEL", "").strip() or DEFAULT_MODEL


def choose_model(models: list[str]) -> str:
    wanted = os.environ.get("PANEL_AI_MODEL", "").strip()
    if wanted and wanted in models:
        return wanted
    for candidate in MODEL_PREFERENCE:
        if candidate in models:
            return candidate
    return models[0]


def list_models(timeout: float = 2.5) -> list[str]:
    try:
        response = httpx.get(f"{ollama_host()}/api/tags", timeout=timeout)
        response.raise_for_status()
        models = response.json().get("models", [])
    except (httpx.HTTPError, ValueError):
        return []
    return [str(row.get("name")) for row in models if isinstance(row, dict) and row.get("name")]


def status() -> dict:
    models = list_models()
    if not models:
        return {
            "ok": True,
            "available": False,
            "model": "",
            "models": [],
            "host": ollama_host(),
        }
    return {
        "ok": True,
        "available": True,
        "model": choose_model(models),
        "models": models,
        "host": ollama_host(),
    }


def _resolve_model() -> str:
    models = list_models()
    if not models:
        raise ApiError(
            "ai_unavailable",
            "Lokal AI (Ollama) işləmir. Ollama-nı başladın: scripts\\ai.ps1",
            503,
        )
    return choose_model(models)


def _cache_conn() -> sqlite3.Connection:
    path = state_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS ai_cache "
        "(key TEXT PRIMARY KEY, value TEXT NOT NULL, ts TEXT)"
    )
    conn.commit()
    return conn


def _cache_key(scope: str, payload: dict) -> str:
    blob = json.dumps(
        {"v": CACHE_VERSION, "scope": scope, "payload": payload},
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha1(blob.encode("utf-8")).hexdigest()


def _cache_get(key: str) -> dict | None:
    conn = _cache_conn()
    try:
        row = conn.execute("SELECT value FROM ai_cache WHERE key=?", (key,)).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    try:
        data = json.loads(row["value"])
    except ValueError:
        return None
    return data if isinstance(data, dict) and data.get("text") else None


def _cache_set(key: str, record: dict) -> None:
    conn = _cache_conn()
    try:
        conn.execute(
            "INSERT INTO ai_cache (key, value, ts) VALUES (?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, ts=excluded.ts",
            (key, json.dumps(record, ensure_ascii=False), time.strftime("%Y-%m-%d %H:%M")),
        )
        conn.commit()
    finally:
        conn.close()


def generate_text(prompt: str, model: str, timeout: float = AI_TIMEOUT) -> str:
    """Ollama `/api/chat` çağırışı (streamsiz, 2048 kontekst)."""
    url = f"{ollama_host()}/api/chat"
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "options": {
            "num_ctx": NUM_CTX,
            "num_predict": NUM_PREDICT,
            "temperature": 0.2,
        },
    }
    try:
        response = httpx.post(url, json=body, timeout=timeout)
    except httpx.TimeoutException as exc:
        raise ApiError("ai_timeout", "AI modeli vaxtında cavab vermədi", 504) from exc
    except httpx.HTTPError as exc:
        raise ApiError("ai_unavailable", "Lokal AI (Ollama) ilə əlaqə yoxdur", 503) from exc
    if response.status_code >= 400:
        raise ApiError("ai_error", f"AI xətası (HTTP {response.status_code})", 502)
    try:
        payload = response.json()
        message = payload.get("message", {})
        text = str(message.get("content", "") if isinstance(message, dict) else "").strip()
    except ValueError as exc:
        raise ApiError("ai_error", "AI cavabı oxunmadı", 502) from exc
    if not text:
        raise ApiError("ai_empty", "AI boş cavab qaytardı", 502)
    return text


def _context_lines(data: dict) -> str:
    rows = [
        ("Başlıq", data.get("title", "")),
        ("Şirkət/Mənbə", data.get("company") or data.get("source") or ""),
        ("Kateqoriya", data.get("kind", "")),
        ("Lokasiya", data.get("location", "")),
        ("Maaş", data.get("salary", "")),
        ("Teqlər", data.get("tags", "")),
        ("Təsvir", data.get("description", "")),
    ]
    return "\n".join(f"- {label}: {value}" for label, value in rows if value)


def build_analyze_prompt(data: dict) -> str:
    context = _context_lines(data)
    if data.get("mode") == "apply":
        if data.get("kind") == "jobs_az":
            language = "Azərbaycan"
        else:
            language = "İngilis"
        subject = "proqram" if data.get("kind") == "education" else "vakansiya"
        return (
            f"Aşağıdakı {subject} üçün {language} dilində qısa (4-5 cümlə) peşəkar müraciət "
            "mesajı yaz. Yalnız verilən məlumatlardan istifadə et, uydurma təcrübə yazma. "
            "Yalnız mesajın mətnini qaytar.\n\n"
            f"Vakansiya:\n{context}"
        )
    return (
        "Bu elanı Azərbaycan dilində sadə dildə 2 qısa cümlə ilə izah et. "
        'Yalnız mətndə olan məlumatı yaz. Sonda "Tövsiyə: ..." şəklində 1 qısa cümlə əlavə et.\n\n'
        f"{context}"
    )


def analyze(data: dict) -> dict:
    fields = (
        "mode",
        "kind",
        "title",
        "company",
        "source",
        "location",
        "salary",
        "tags",
        "description",
    )
    payload = {field: data.get(field, "") or "" for field in fields}
    payload["mode"] = payload["mode"] or "summary"
    key = _cache_key("analyze", payload)
    cached = _cache_get(key)
    if cached:
        return {"ok": True, **cached, "cached": True}

    model = _resolve_model()
    text = generate_text(build_analyze_prompt(payload), model)
    record = {"text": text, "model": model, "ts": time.strftime("%Y-%m-%d %H:%M")}
    _cache_set(key, record)
    return {"ok": True, **record, "cached": False}


def build_digest_prompt(items: list[dict]) -> str:
    lines = []
    for item in items:
        title = str(item.get("title", ""))[:140]
        meta = " · ".join(
            part
            for part in (
                str(item.get("kind", "")),
                str(item.get("company") or item.get("source") or ""),
                str(item.get("published", ""))[:10],
            )
            if part
        )
        lines.append(f"- [{meta}] {title}")
    body = "\n".join(lines)
    return (
        "Aşağıdakı elan başlıqlarını Azərbaycan dilində 3 qısa bülletlə ümumiləşdir. "
        "Yalnız bu başlıqlardan danış, yeni məlumat əlavə etmə. "
        'Sonda "Tövsiyə: ..." şəklində 1 qısa cümlə yaz.\n\n'
        f"Başlıqlar:\n{body}"
    )


def digest(hours: int = 24, kind: str = "all") -> dict:
    items = items_service.query_items(kind=kind or "all", hours=int(hours), limit=DIGEST_LIMIT)
    if not items:
        raise ApiError("ai_empty", "Xülasə üçün elan tapılmadı", 404)
    signature = "|".join(f"{row.get('uid', '')}:{row.get('title', '')}" for row in items)
    key = _cache_key(
        "digest",
        {"hours": int(hours), "kind": kind or "all", "sig": signature},
    )
    cached = _cache_get(key)
    if cached:
        return {"ok": True, **cached, "cached": True}

    model = _resolve_model()
    text = generate_text(build_digest_prompt(items), model)
    record = {
        "text": text,
        "model": model,
        "ts": time.strftime("%Y-%m-%d %H:%M"),
        "items": len(items),
    }
    _cache_set(key, record)
    return {"ok": True, **record, "cached": False}
