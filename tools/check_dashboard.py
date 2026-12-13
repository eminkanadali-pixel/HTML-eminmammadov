# -*- coding: utf-8 -*-
"""Panel.html yoxlamasi: JS sintaksisi + snapshot mezmunu."""
import json
import re
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "Panel.html"
html = open(PATH, encoding="utf-8").read()

print("fayl           :", PATH)
print("olcu KB        :", round(len(html) / 1024, 1))
print("placeholder    :", "__SNAPSHOT__" in html)
print("script bloku   :", html.count("<script>"))
print("html bitir     :", html.rstrip().endswith("</html>"))

m = re.search(r"const EMBEDDED = (\{.*?\});\s*</script>", html, re.S)
if m:
    data = json.loads(m.group(1))
    print("snapshot JSON  : OK")
    for k in ("news_az", "news_tech", "jobs_az", "jobs_remote", "learning", "places"):
        print("   %-13s %d" % (k, len(data.get(k) or [])))
    print("   generated_at :", data.get("generated_at"))
    print("   stats gun    :", len(data.get("stats") or []))
else:
    print("snapshot JSON  : TAPILMADI")

scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
js = "\n;\n".join(s for s in scripts if s.strip())
open("_check.js", "w", encoding="utf-8").write(js)
print("js fayl        : _check.js (%d simvol)" % len(js))
