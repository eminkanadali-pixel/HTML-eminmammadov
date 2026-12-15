"""Manual izləmə: avtomatik çəkilməyən qurumlar üçün birbaşa karyera linkləri."""

from __future__ import annotations

import json
from typing import Any

from ..paths import DATA_ROOT


def list_manual_watch() -> dict[str, Any]:
    path = DATA_ROOT / "data" / "manual_watch.json"
    items: list[dict[str, str]] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data.get("items", []) if isinstance(data, dict) else data
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, dict):
                    continue
                name = str(row.get("name") or "").strip()
                url = str(row.get("url") or "").strip()
                if not name or not url.startswith(("http://", "https://")):
                    continue
                items.append(
                    {
                        "name": name,
                        "category": str(row.get("category") or ""),
                        "url": url,
                        "reason": str(row.get("reason") or ""),
                    }
                )
    except (OSError, ValueError):
        items = []
    return {"total": len(items), "items": items}
