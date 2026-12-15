# -*- coding: utf-8 -*-
"""panel_template.html + data/live.json -> Panel.html"""
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)

from common import SOURCE_HOME  # noqa: E402

ROOT = os.environ.get("PANEL_HOME") or os.path.dirname(TOOLS)
TEMPLATE = os.path.join(TOOLS, "panel_template.html")
LIVE = os.path.join(ROOT, "data", "live.json")
OUT = os.path.join(ROOT, "Panel.html")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def js_json(obj):
    """JSON-u inline <script> üçün təhlükəsiz edir."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def main():
    if not os.path.exists(TEMPLATE):
        print("XETA: tools/panel_template.html tapilmadi")
        return 1

    html = read(TEMPLATE)
    live = {}
    if os.path.exists(LIVE):
        try:
            live = json.loads(read(LIVE))
        except Exception as e:
            print("live.json oxunmadi:", e)

    out = html.replace("__SNAPSHOT__", js_json(live), 1)
    out = out.replace("__SOURCE_HOME__", js_json(SOURCE_HOME), 1)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)

    counts = (live.get("counts") or {}) if isinstance(live, dict) else {}
    total = sum((v or {}).get("total", 0) for v in counts.values())
    print("OK ->", OUT)
    print("  bazada elan :", total)
    print("  menbe sayi  :", len(SOURCE_HOME))
    print("  olcu        : %.1f KB" % (len(out.encode("utf-8")) / 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
