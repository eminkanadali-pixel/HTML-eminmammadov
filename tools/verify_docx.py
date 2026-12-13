# -*- coding: utf-8 -*-
"""Iki docx faylini yoxlayir: python tools/verify_docx.py"""
import json
import os
import re
import zipfile

FILES = ["Sexsi-Komekci-Paneli.docx", "Sexsi-Komekci-Paneli-Sahsi.docx"]

for path in FILES:
    if not os.path.exists(path):
        print("YOXDUR:", path)
        continue
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None, "zip korlanib: " + path
        xml = z.read("word/document.xml").decode("utf-8")

    texts = re.findall(r"<w:t(?:\s[^>]*)?>(.*?)</w:t>", xml, re.S)
    full = "".join(texts)
    underscores = len(re.findall(r"_{5,}", full))

    print("=" * 60)
    print(path)
    print("  simvol        :", len(full))
    print("  cedvel        :", xml.count("<w:tbl>"))
    print("  link          :", xml.count("<w:hyperlink"))
    print("  checkbox(w14) :", xml.count("w14:checkbox"))
    print("  noProof (dalga):", xml.count("<w:noProof/>"))
    print("  '_____' setir :", underscores, "(0 olmali)")

if os.path.exists("data/live.json"):
    live = json.load(open("data/live.json", encoding="utf-8"))
    print("\nlive.json:", live["generated_at"],
          "| xeber", len(live["news_az"]), "| vak.AZ", len(live["jobs_az"]),
          "| remote", len(live["jobs_remote"]), "| xeta", live["errors"] or "yoxdur")
