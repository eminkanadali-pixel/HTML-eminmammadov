# -*- coding: utf-8 -*-
"""
Sahsi qeyd fayli yaradir: Sexsi-Komekci-Paneli-Sahsi.docx
Bu fayl avtomatik yenilenme ile TOXUNULMUR - bir defe yaradilir, sonra sizde qalir.

    python tools/make_personal_docx.py          # yoxdursa yaradir
    python tools/make_personal_docx.py --force  # sifirdan yeniden yaradir (DIQQET: kohne silinir)
"""
import os
import sys

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT_DIR, "Sexsi-Komekci-Paneli-Sahsi.docx")

# Bu fayl bir defe yaradilir - movcuddursa TOXUNMURUQ (yazilariniz itmesin)
if os.path.exists(OUT_PATH) and "--force" not in sys.argv:
    print("Movcuddur, toxunmadi:", OUT_PATH)
    print("Sifirdan yaratmaq ucun: python tools/make_personal_docx.py --force")
    sys.exit(0)

ACCENT = RGBColor(0x1F, 0x6F, 0x54)
GREY = RGBColor(0x59, 0x59, 0x59)

doc = Document()
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")

for name, size, color in (("Heading 1", 15, ACCENT), ("Heading 2", 12, RGBColor(0x1A, 0x1A, 0x1A))):
    st = doc.styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = color
    st.paragraph_format.space_before = Pt(12)
    st.paragraph_format.space_after = Pt(4)

for section in doc.sections:
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)


def para(text="", bold=False, italic=False, size=None, color=None, align=None):
    p = doc.add_paragraph()
    if text:
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
    if align is not None:
        p.alignment = align
    return p


def add_checkbox(paragraph, checked=False):
    sdt = OxmlElement("w:sdt")
    sdtPr = OxmlElement("w:sdtPr")
    rPr = OxmlElement("w:rPr")
    rPr.append(OxmlElement("w:noProof"))
    sdtPr.append(rPr)
    cb = OxmlElement("w14:checkbox")
    val = OxmlElement("w14:checked")
    val.set(qn("w14:val"), "1" if checked else "0")
    cb.append(val)
    for tag, code in (("w14:checkedState", "2612"), ("w14:uncheckedState", "2610")):
        el = OxmlElement(tag)
        el.set(qn("w14:val"), code)
        el.set(qn("w14:font"), "MS Gothic")
        cb.append(el)
    sdtPr.append(cb)
    sdt.append(sdtPr)

    content = OxmlElement("w:sdtContent")
    run = OxmlElement("w:r")
    run_rPr = OxmlElement("w:rPr")
    fonts = OxmlElement("w:rFonts")
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia"):
        fonts.set(qn(attr), "MS Gothic")
    run_rPr.append(fonts)
    run_rPr.append(OxmlElement("w:noProof"))
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "26")
    run_rPr.append(sz)
    run.append(run_rPr)
    t = OxmlElement("w:t")
    t.text = "\u2612" if checked else "\u2610"
    run.append(t)
    content.append(run)
    sdt.append(content)
    paragraph._p.append(sdt)


def check(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Cm(0.4)
    add_checkbox(p)
    p.add_run("    ")
    p.add_run(text)
    return p


def set_row_height(row, cm_val):
    trPr = row._tr.get_or_add_trPr()
    trHeight = OxmlElement("w:trHeight")
    trHeight.set(qn("w:val"), str(int(cm_val * 567)))
    trHeight.set(qn("w:hRule"), "atLeast")
    trPr.append(trHeight)


def make_table(headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    try:
        table.style = "Light Grid Accent 1"
    except KeyError:
        table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0]
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), "1F6F54")
        tcPr.append(shd)
    for row in rows:
        cells = table.add_row().cells
        for c in cells:
            c.text = ""
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    return table


# =====================================================================
# MEZMUN
# =====================================================================
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_before = Pt(20)
r = t.add_run("ŞƏXSİ QEYDLƏRİM")
r.bold = True
r.font.size = Pt(26)
r.font.color.rgb = ACCENT

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Bu fayl avtomatik yenilənmir — yazdıqlarınız heç vaxt silinmir")
r.font.size = Pt(10)
r.italic = True
r.font.color.rgb = GREY

doc.add_heading("1.  Mənim məlumatlarım", level=1)
tbl = make_table(["Şəhər / rayon", "Peşə / maraq sahəsi", "Aylıq büdcə (₼)"],
                 [["", "", ""], ["", "", ""]], widths=[5.8, 5.8, 4.4])
for row in tbl.rows[1:]:
    set_row_height(row, 1.0)
para("Xanalara klik edib yazın (qırmızı dalğa çıxmır).", italic=True, size=9, color=GREY)

doc.add_heading("2.  Yoxlama siyahısı — klikləyin, işarələnir", level=1)
for item in ["LinkedIn-də \"Job alert\" quruldu (gündəlik bildiriş)",
             "JobSearch.az-da kateqoriya abunəliyi aktivdir",
             "Google Alerts: 2 mövzu + 1 vakansiya açar sözü",
             "2 newsletter abunəliyi (TLDR + The Batch)",
             "1 pulsuz sertifikatlı kurs seçildi və başlandı",
             "Şəhərdə 1 pulsuz muzey/park ziyarət edildi",
             "3 məkan cədvəli dolduruldu"]:
    check(item)
para("Öz maddələrinizi əlavə edin:", italic=True, size=9, color=GREY)
for _ in range(4):
    check("")

doc.add_heading("3.  Mənim 3 məkanım", level=1)
tbl = make_table(["Məkan", "Nə ilə fərqlənir", "Kimə uyğun", "Qiymət"],
                 [["", "", "", ""] for _ in range(4)],
                 widths=[4.2, 4.6, 3.4, 3.8])
for row in tbl.rows[1:]:
    set_row_height(row, 1.0)

doc.add_heading("4.  Müraciət etdiyim vakansiyalar", level=1)
tbl = make_table(["Tarix", "Şirkət / vəzifə", "Mənbə", "Nəticə"],
                 [["", "", "", ""] for _ in range(10)],
                 widths=[2.6, 6.6, 3.2, 3.4])
for row in tbl.rows[1:]:
    set_row_height(row, 0.75)

doc.add_heading("5.  Qeydlər", level=1)
tbl = make_table(["Qeyd"], [[""] for _ in range(12)], widths=[16.0])
for row in tbl.rows[1:]:
    set_row_height(row, 1.0)

para("Yeniləmə: bu fayl heç vaxt avtomatik dəyişmir. Silmək istəsəniz özünüz silin.",
     italic=True, size=9, color=GREY)


def disable_spellcheck(document):
    def mark(paragraph):
        for r in paragraph.runs:
            r.font.no_proof = True

    for p in document.paragraphs:
        mark(p)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    mark(p)


disable_spellcheck(doc)
doc.save(OUT_PATH)
print("OK ->", OUT_PATH)
