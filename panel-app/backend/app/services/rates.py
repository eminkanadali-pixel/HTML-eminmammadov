"""Mərkəzi Bankın (CBAR) rəsmi valyuta məzənnələri servisi.

Mənbə: https://www.cbar.az/currencies/{dd.mm.yyyy}.xml (rəsmi XML bülleteni).
Məzənnələr `app.db -> rates` cədvəlində keşlənir, 12 saatdan sonra yenilənir,
mənbə əlçatmaz olduqda son uğurlu məlumat `stale=True` ilə qaytarılır.
"""

from __future__ import annotations

import threading
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from typing import Any

import httpx

from ..db.connection import state_connection

CBAR_URL_TEMPLATE = "https://www.cbar.az/currencies/{stamp}.xml"
CBAR_HOME = "https://www.cbar.az/"
CACHE_TTL_HOURS = 12
STALE_HOURS = 36
MAX_FALLBACK_DAYS = 7
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 SexsiKomekciPanel/2.1"
)

_refresh_lock = threading.Lock()


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def parse_cbar_xml(text: str) -> dict[str, Any]:
    """CBAR XML bülletenindən xarici valyuta məzənnələrini oxuyur."""
    root = ET.fromstring(text)
    raw_date = str(root.attrib.get("Date") or "").strip()
    iso_date = date.today().isoformat()
    if raw_date:
        try:
            iso_date = datetime.strptime(raw_date, "%d.%m.%Y").date().isoformat()
        except ValueError:
            pass
    items: list[dict[str, Any]] = []
    for val_type in root.findall("ValType"):
        if (val_type.attrib.get("Type") or "").strip() != "Xarici valyutalar":
            continue
        for node in val_type.findall("Valute"):
            code = (node.attrib.get("Code") or "").strip().upper()
            name = (node.findtext("Name") or "").strip()
            nominal_text = (node.findtext("Nominal") or "1").strip()
            value_text = (node.findtext("Value") or "").strip()
            if not code or not value_text:
                continue
            try:
                nominal = int(float(nominal_text.replace(",", ".")))
            except ValueError:
                nominal = 1
            try:
                value = float(value_text.replace(",", "."))
            except ValueError:
                continue
            if value <= 0:
                continue
            items.append(
                {
                    "code": code,
                    "name": name,
                    "nominal": max(1, nominal),
                    "value": value,
                    "date": iso_date,
                }
            )
    if not items:
        raise ValueError("CBAR XML-də valyuta tapılmadı")
    return {"date": iso_date, "items": items}


def fetch_cbar_rates(timeout: float = 15.0) -> tuple[dict[str, Any], str]:
    """Rəsmi CBAR XML-ni götürür; bugünkü fayl yoxdursa əvvəlki günlərə baxır."""
    last_error: Exception | None = None
    for offset in range(0, MAX_FALLBACK_DAYS + 1):
        day = date.today() - timedelta(days=offset)
        url = CBAR_URL_TEMPLATE.format(stamp=day.strftime("%d.%m.%Y"))
        try:
            response = httpx.get(
                url,
                timeout=timeout,
                follow_redirects=True,
                headers={"User-Agent": USER_AGENT, "Accept": "application/xml,text/xml"},
            )
            if response.status_code != 200:
                last_error = RuntimeError(f"CBAR HTTP {response.status_code}")
                continue
            parsed = parse_cbar_xml(response.text)
            return parsed, url
        except (httpx.HTTPError, ET.ParseError, ValueError) as exc:
            last_error = exc
            continue
    raise RuntimeError(f"CBAR məlumatı alınmadı: {last_error}")


def _load_cached() -> dict[str, Any] | None:
    with state_connection() as conn:
        latest = conn.execute("SELECT MAX(date) FROM rates").fetchone()
        latest_date = str(latest[0] or "") if latest else ""
        if not latest_date:
            return None
        rows = conn.execute(
            "SELECT date, code, name, nominal, value, updated_at FROM rates "
            "WHERE date = ? ORDER BY code",
            (latest_date,),
        ).fetchall()
    if not rows:
        return None
    return {
        "date": latest_date,
        "updated_at": str(rows[0]["updated_at"] or ""),
        "items": [
            {
                "code": str(row["code"]),
                "name": str(row["name"] or ""),
                "nominal": int(row["nominal"] or 1),
                "value": float(row["value"]),
                "date": str(row["date"]),
                "updated_at": str(row["updated_at"] or ""),
            }
            for row in rows
        ],
    }


def _save(parsed: dict[str, Any], source_url: str) -> dict[str, Any]:
    stamp = _now()
    with state_connection() as conn:
        for item in parsed["items"]:
            conn.execute(
                "INSERT INTO rates (date, code, name, nominal, value, updated_at) "
                "VALUES (?,?,?,?,?,?) ON CONFLICT(date, code) DO UPDATE SET "
                "name=excluded.name, nominal=excluded.nominal, value=excluded.value, "
                "updated_at=excluded.updated_at",
                (
                    parsed["date"],
                    item["code"],
                    item["name"],
                    item["nominal"],
                    item["value"],
                    stamp,
                ),
            )
        cutoff = (date.today() - timedelta(days=60)).isoformat()
        conn.execute("DELETE FROM rates WHERE date < ?", (cutoff,))
        conn.commit()
    cached = _load_cached() or {"date": parsed["date"], "updated_at": stamp, "items": []}
    cached["source_url"] = source_url
    return cached


def _age_hours(stamp: str) -> float:
    if not stamp:
        return 9999.0
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            then = datetime.strptime(stamp[:19], fmt)
            return max(0.0, (datetime.now() - then).total_seconds() / 3600.0)
        except ValueError:
            continue
    return 9999.0


def _payload(
    cached: dict[str, Any] | None,
    *,
    stale: bool = False,
    error: str = "",
    source_url: str = "",
) -> dict[str, Any]:
    if not cached:
        return {
            "ok": True,
            "available": False,
            "base": "AZN",
            "source": "Azərbaycan Respublikası Mərkəzi Bankı",
            "source_url": source_url or CBAR_HOME,
            "date": "",
            "updated_at": "",
            "stale": True,
            "error": error,
            "items": [],
        }
    return {
        "ok": True,
        "available": True,
        "base": "AZN",
        "source": "Azərbaycan Respublikası Mərkəzi Bankı",
        "source_url": cached.get("source_url") or source_url or CBAR_HOME,
        "date": cached.get("date", ""),
        "updated_at": cached.get("updated_at", ""),
        "stale": stale,
        "error": error,
        "items": cached.get("items", []),
    }


def get_rates(force: bool = False) -> dict[str, Any]:
    """Keşdən və ya CBAR-dan rəsmi məzənnələri qaytarır."""
    with _refresh_lock:
        cached = _load_cached()
        age = _age_hours(cached.get("updated_at", "")) if cached else 9999.0
        if cached and not force and age < CACHE_TTL_HOURS:
            return _payload(cached, stale=age > STALE_HOURS)
        try:
            parsed, source_url = fetch_cbar_rates()
            saved = _save(parsed, source_url)
            return _payload(saved, stale=False)
        except Exception as exc:  # noqa: BLE001 - son uğurlu keş qorunur
            message = str(exc) or type(exc).__name__
            if cached:
                return _payload(cached, stale=True, error=message)
            return _payload(None, stale=True, error=message)
