# -*- coding: utf-8 -*-
#"""panel_template.html + dizayn qati + live.json -> Panel.html"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
TEMPLATE = os.path.join(TOOLS, "panel_template.html")
LIVE = os.path.join(ROOT, "data", "live.json")
OUT = os.path.join(ROOT, "Panel.html")

CSS_FILES = []
JS_FILES = []


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def collect(names):
    parts = []
    for n in names:
        p = os.path.join(TOOLS, n)
        if os.path.exists(p):
            parts.append("/* --- %s --- */\n" % n + read(p))
    return "\n".join(parts)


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

    payload = json.dumps(live, ensure_ascii=False).replace("</", "<\\/")
    out = html.replace("__SNAPSHOT__", payload)

    css = collect(CSS_FILES)
    if css:
        out = out.replace("</head>", "<style>\n" + css + "\n</style>\n</head>", 1)

    js = collect(JS_FILES)
    if js:
        out = out.replace("</body>", "<script>\n" + js + "\n</script>\n</body>", 1)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(out)

    counts = live.get("counts", {}) or {}
    total = sum((v or {}).get("total", 0) for v in counts.values())
    print("OK ->", OUT)
    print("  bazada elan :", total)
    print("  css qati    :", len(css), "simvol")
    print("  js qati     :", len(js), "simvol")
    print("  olcu        : %.1f KB" % (len(out) / 1024))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())