# -*- coding: utf-8 -*-
"""data/live.json mezmununa qisa baxis."""
import json

d = json.load(open("data/live.json", encoding="utf-8"))
print("yenilenme:", d["generated_at"], "| xeta:", d["errors"] or "yoxdur")

print("\n[XEBER AZ]")
for x in d["news_az"][:5]:
    print("  -", x["title"][:72], "|", x["source"][:22])

print("\n[XEBER EN]")
for x in d["news_global"][:4]:
    print("  -", x["title"][:72], "|", x["points"], "bal")

print("\n[VAKANSIYA AZ]")
for x in d["jobs_az"][:6]:
    print("  -", x["title"][:45], "|", x["company"][:20], "|", x["date"], "|", x["url"][-28:])

print("\n[REMOTE]")
for x in d["jobs_remote"][:5]:
    print("  -", x["title"][:40], "|", x["company"][:18], "|", x["date"], "|", x["location"][:18])
