# -*- coding: utf-8 -*-
"""
Sexsi Komekci Paneli Word (.docx) fayli yaradir.

    python tools/fetch_live.py        # 1) canli datani cek  (data/live.json)
    python tools/make_panel_docx.py   # 2) Word faylini yenile
"""
import json
import os
from datetime import datetime

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Pt, RGBColor, Cm

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT_DIR, "Sexsi-Komekci-Paneli.docx")
LIVE_PATH = os.path.join(ROOT_DIR, "data", "live.json")

MONTHS_AZ = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul",
             "avqust", "sentyabr", "oktyabr", "noyabr", "dekabr"]


def load_live():
    if not os.path.exists(LIVE_PATH):
        return None
    try:
        with open(LIVE_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


LIVE = load_live()

CFG = {}
_cfg_path = os.path.join(ROOT_DIR, "data", "config.json")
if os.path.exists(_cfg_path):
    try:
        with open(_cfg_path, encoding="utf-8") as f:
            CFG = json.load(f)
    except Exception:
        CFG = {}

CITY = str(CFG.get("city", "") or "").strip()
_now = datetime.now()
TODAY_AZ = "%d %s %d" % (_now.day, MONTHS_AZ[_now.month - 1], _now.year)

ACCENT = RGBColor(0x1F, 0x6F, 0x54)      # yasil
DARK = RGBColor(0x1A, 0x1A, 0x1A)
GREY = RGBColor(0x59, 0x59, 0x59)
LINK = RGBColor(0x05, 0x63, 0xC1)

doc = Document()

# ---------- Umumi uslublar ----------
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.paragraph_format.space_after = Pt(4)
normal.paragraph_format.line_spacing = 1.08

for name, size, color in (("Heading 1", 16, ACCENT),
                          ("Heading 2", 12.5, DARK),
                          ("Heading 3", 11, GREY)):
    st = doc.styles[name]
    st.font.name = "Calibri"
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = color
    st.paragraph_format.space_before = Pt(12)
    st.paragraph_format.space_after = Pt(4)
    st.paragraph_format.keep_with_next = True

for section in doc.sections:
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)


# ---------- Komekci funksiyalar ----------
def para(text="", bold=False, italic=False, size=None, color=None,
         align=None, space_after=None, style=None):
    p = doc.add_paragraph(style=style)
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
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Cm(0.75 + 0.6 * level)
    _rich(p, text)
    return p


def numbered(text):
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.space_after = Pt(2)
    _rich(p, text)
    return p


def add_checkbox(paragraph, checked=False):
    """Word-de klikle isarelenen (content control) real checkbox."""
    sdt = OxmlElement("w:sdt")
    sdtPr = OxmlElement("w:sdtPr")

    rPr = OxmlElement("w:rPr")
    rPr.append(OxmlElement("w:noProof"))
    sdtPr.append(rPr)

    cb = OxmlElement("w14:checkbox")
    is_checked = OxmlElement("w14:checked")
    is_checked.set(qn("w14:val"), "1" if checked else "0")
    cb.append(is_checked)
    cs = OxmlElement("w14:checkedState")
    cs.set(qn("w14:val"), "2612")
    cs.set(qn("w14:font"), "MS Gothic")
    cb.append(cs)
    us = OxmlElement("w14:uncheckedState")
    us.set(qn("w14:val"), "2610")
    us.set(qn("w14:font"), "MS Gothic")
    cb.append(us)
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
    return sdt


def check(text, checked=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Cm(0.4)
    add_checkbox(p, checked)
    p.add_run("    ")
    _rich(p, text)
    return p


def set_row_height(row, cm_val):
    trPr = row._tr.get_or_add_trPr()
    trHeight = OxmlElement("w:trHeight")
    trHeight.set(qn("w:val"), str(int(cm_val * 567)))   # cm -> twips
    trHeight.set(qn("w:hRule"), "atLeast")
    trPr.append(trHeight)


def disable_spellcheck(document):
    """Qirmizi dalgalari sondurur (Word azerbaycan sozlerini tanimadigi ucun)."""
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


def _rich(p, text):
    """**qalin** ve [metn](url) markdown-lerini Word-e cevirir."""
    import re
    tokens = re.split(r"(\*\*.+?\*\*|\[[^\]]+\]\([^)]+\))", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = p.add_run(tok[2:-2])
            r.bold = True
        elif tok.startswith("[") and "](" in tok:
            label = tok[1:tok.index("]")]
            url = tok[tok.index("](") + 2:-1]
            add_hyperlink(p, url, label)
        else:
            p.add_run(tok)


def add_hyperlink(paragraph, url, text):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    link.append(run)
    paragraph._p.append(link)


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def make_table(headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    try:
        table.style = "Light Grid Accent 1"
    except KeyError:
        table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True

    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader")
    tblHeader.set(qn("w:val"), "true")
    trPr.append(tblHeader)

    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(10)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(cell, "1F6F54")

    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            _rich(p, val)
            for r in p.runs:
                r.font.size = Pt(9.5)

    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------- Domenleri kliklene bilen linke cevirme ----------
import re
from copy import deepcopy

URL_RE = re.compile(
    r"((?:[a-z0-9][a-z0-9-]*\.)+(?:com|org|az|io|tech|ai|co|net|edu|gov|me|app|dev|ma|info|biz|online|xyz|us|uk|tv)"
    r"(?:/[A-Za-z0-9/_\-\.]*)?)",
    re.IGNORECASE,
)


def _plain_run(orig_r, text):
    r = deepcopy(orig_r)
    for child in list(r):
        if child.tag != qn("w:rPr"):
            r.remove(child)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    return r


def _link_run(paragraph, orig_r, url, text):
    r = _plain_run(orig_r, text)
    rPr = r.find(qn("w:rPr"))
    if rPr is None:
        rPr = OxmlElement("w:rPr")
        r.insert(0, rPr)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    r_id = paragraph.part.relate_to("https://" + url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), r_id)
    h.append(r)
    return h


def linkify(paragraph):
    for run in list(paragraph.runs):
        text = run.text
        matches = list(URL_RE.finditer(text))
        if not matches:
            continue
        anchor = run._r
        parent = anchor.getparent()
        idx = parent.index(anchor)
        new_elems, pos = [], 0
        for m in matches:
            if m.start() > pos:
                new_elems.append(_plain_run(anchor, text[pos:m.start()]))
            new_elems.append(_link_run(paragraph, anchor, m.group(0), m.group(0)))
            pos = m.end()
        if pos < len(text):
            new_elems.append(_plain_run(anchor, text[pos:]))
        for offset, el in enumerate(new_elems):
            parent.insert(idx + offset, el)
        parent.remove(anchor)


def linkify_document(document):
    for p in document.paragraphs:
        linkify(p)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    linkify(p)


# =====================================================================
# BASLIQ SEHIFESI
# =====================================================================
t = doc.add_paragraph()
t.alignment = WD_ALIGN_PARAGRAPH.CENTER
t.paragraph_format.space_before = Pt(40)
r = t.add_run("ŞƏXSİ KÖMƏKÇİ PANELİ")
r.bold = True
r.font.size = Pt(30)
r.font.color.rgb = ACCENT

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = sub.add_run("Təhsil  ·  Gəzməli yerlər  ·  Məkanlar  ·  Texnologiya və iş imkanları")
r.font.size = Pt(12)
r.font.color.rgb = GREY

info = doc.add_paragraph()
info.alignment = WD_ALIGN_PARAGRAPH.CENTER
info.paragraph_format.space_before = Pt(18)
r = info.add_run("Hazırlanma tarixi: " + TODAY_AZ
                 + "     |     Dil: Azərbaycan\n" + ("Canlı data: " + LIVE["generated_at"]
                                                    if LIVE else "Canlı data: hələ yoxdur"))
r.font.size = Pt(9.5)
r.italic = True
r.font.color.rgb = GREY

doc.add_paragraph()
fill = make_table(
    ["Şəhər / rayon", "Peşə / maraq sahəsi", "Aylıq büdcə (₼)"],
    [[CITY, "", ""], ["", "", ""]],
    widths=[5.8, 5.8, 4.4],
)
for row in fill.rows[1:]:
    set_row_height(row, 0.95)

para("Xanalara klik edib birbaşa yazın. ⚠️ Bu fayl hər gün avtomatik yenilənir — buradaki "
     "yazılar silinəcək. Şəxsi qeydləriniz üçün ayrıca fayl var: "
     "**Sexsi-Komekci-Paneli-Sahsi.docx** (orada heç nə silinmir).",
     italic=True, size=9.5, color=GREY)

para("Necə istifadə etməli: bölmə 1–4-də sizin şəhərinizə uyğun variantları işarələyin (☐ — "
     "üzərinə klikləyin, işarələnir). Bölmə 5 canlı datadır, bölmə 6 həftəlik rutindir.",
     italic=True, size=9.5, color=GREY)

doc.add_heading("Mənbələrin yoxlanma statusu", level=2)
make_table(
    ["Mənbə", "Status", "Qeyd"],
    [["JobSearch.az", "✅ Yoxlanıldı – aktiv", "2006–2026 fəaliyyətdə; \"Abunə – kateqoriyalar\" (alert) funksiyası var"],
     ["Glorri (glorri.com)", "✅ Yoxlanıldı – aktiv", "\"Vakansiyalar\" bölməsi işləyir; şirkətlərin karyera səhifələri açıqdır"],
     ["Technest (technest.az)", "⚠️ Sayt botları bloklayır", "Birbaşa link açılmaya bilər → Google-da \"Technest qeydiyyat\" yazın"],
     ["KOBİA / İDDA (dövlət)", "⚠️ Xarici sorğunu bloklayır", "Azərbaycandan açılır; axtarış adı ilə tapın"]],
    widths=[4.2, 4.2, 7.6],
)

page_break()

# =====================================================================
# 1. TEHSIL VE INKISAF
# =====================================================================
doc.add_heading("1.  Təhsil və inkişaf", level=1)
para("Məntiq: əvvəl pulsuz dövlət/yerli proqramlar, sonra pulsuz beynəlxalq sertifikatlar. "
     "Hər ikisi pulsuzdur — fərq yalnız dil və vaxtdadır.", italic=True, size=9.5, color=GREY)

doc.add_heading("A. Yerli və pulsuz (əvvəl bunlar)", level=2)
make_table(
    ["Təklif", "Axtarış adı / link", "Nə üçün seçilir"],
    [["**Technest** – dövlət təhsil proqramı",
      "google.com → \"Technest qeydiyyat\" / technest.az",
      "Tam **pulsuz** IT kursları (proqramlaşdırma, data, kibertəhlükəsizlik) + sertifikat. Ən güclü pulsuz variantdır"],
     ["**KOBİA təlimləri**", "kobia.gov.az → Təlimlər",
      "Pulsuz, sertifikatlı biznes təlimləri; regionlarda da keçirilir"],
     ["**DOST mərkəzləri**", "google.com → \"DOST İnklüziv İnkişaf Mərkəzi təlim\"",
      "Pulsuz peşə və yumşaq bacarıqlar (soft skills) kursları"],
     ["**Gənclər Mərkəzi / Gənclər Evi**", "google.com → \"[şəhəriniz] gənclər mərkəzi\"",
      "Pulsuz klublar, dil danışıq klubları, layihə yazma təlimləri"],
     ["**Heydər Əliyev Mərkəzi** (hər rayonda var)", "google.com → \"Heydər Əliyev Mərkəzi [rayon]\"",
      "Çox vaxt **pulsuz**: konsert, sərgi, kitabxana, bəzən IT kursları"],
     ["**Universitetlərin açıq dərsləri**", "google.com → \"[universitet] açıq mühazirə\"",
      "Pulsuz, istənilən şəxs üçün açıq mühazirələr"]],
    widths=[4.0, 4.6, 7.4],
)

doc.add_heading("B. Onlayn, beynəlxalq — pulsuz və sertifikatlı", level=2)
make_table(
    ["Platforma", "Link", "Nə üçün"],
    [["freeCodeCamp", "freecodecamp.org", "Proqramlaşdırma, 3000+ saat, tamamilə pulsuz sertifikat"],
     ["Microsoft Learn", "learn.microsoft.com", "Pulsuz modullar; rəsmi imtahanlara endirim"],
     ["Google Skillshop / Cloud Skills Boost", "skillshop.exceedlms.com", "Rəsmi Google sertifikatları (Ads, Analytics, Cloud)"],
     ["Cisco SkillsForAll", "skillsforall.com", "Kibertəhlükəsizlik və şəbəkə, pulsuz sertifikat"],
     ["AWS Skill Builder", "skillbuilder.aws", "Bulud əsasları (free tier)"],
     ["IBM SkillsBuild", "skillsbuild.org", "AI, data; pulsuz rəqəmsal nişan (badge)"],
     ["Kaggle Learn", "kaggle.com/learn", "Data/AI üzrə 4–8 saatlıq mikro-kurslar"],
     ["Harvard CS50", "cs50.harvard.edu", "Proqramlaşdırmaya ən yaxşı giriş (pulsuz audit)"],
     ["HubSpot Academy / Semrush Academy", "academy.hubspot.com", "Marketinq, pulsuz sertifikat"],
     ["Coursera – Financial Aid", "coursera.org", "Ödənişli kursu pulsuz almaq üçün müraciət yolu"]],
    widths=[4.4, 4.2, 7.4],
)
para("Qeyd: sertifikatın \"pulsuz\" olması üçün kursun öz səhifəsində \"Certificate: Free\" yazısını yoxlayın — "
     "bəzi platformalar dərsi pulsuz, sertifikatı ödənişli verir.", italic=True, size=9.5, color=GREY)

page_break()

# =====================================================================
# 2. GEZMELI-GORMELI YERLER
# =====================================================================
doc.add_heading("2.  Gəzməli-görməli yerlər (pulsuz və ya ucuz)", level=1)

doc.add_heading("A. Pulsuz giriş qaydaları — bunları bilmək ən çox pul qazandırır", level=2)
bullet("**18 May – Beynəlxalq Muzey Günü:** bir çox dövlət muzeyinə giriş **pulsuz**dur.")
bullet("**Şagird / tələbə bileti:** demək olar hər muzeydə 50–100 % endirim — vəsiqəni özünüzlə aparın.")
bullet("**Dövlət muzeyləri** (Nizami, İncəsənət, Tarix, Xalça) xüsusi günlərdə pulsuz olur — qapıda soruşun.")
bullet("**Açıq qapı günləri:** muzeylərin sosial media səhifələrini izləyin, ayda 1–2 dəfə olur.")
bullet("**Dövlət qoruqları:** giriş haqqı simvolikdir (₼2–10), bələdçi ayrıca ödənişlidir — qrupla gedin, adambaşına düşən xərc azalır.")

doc.add_heading("B. Yerli (hər şəhərdə işləyən variantlar)", level=2)
make_table(
    ["Yer", "Nə üçün", "Xərc"],
    [["Şəhər bulvarı / dənizkənarı park", "Pulsuz, uşaqlarla gəzinti üçün ən rahat", "Pulsuz"],
     ["Heydər Əliyev Mərkəzi (rayon mərkəzlərində)", "Pulsuz sərgilər, tədbirlər, kitabxana", "Pulsuz"],
     ["Mərkəzi kitabxana", "Səssiz iş yeri, internet, tıxacdan qaçmaq üçün", "Pulsuz"],
     ["Şəhər parkları və \"Dağüstü / Baxış\" nöqtələri", "Pulsuz mənzərə, foto üçün", "Pulsuz"],
     ["Tarixi məhəllələrdə piyada gəzinti", "Google Maps → \"tarixi abidə\" ilə marşrut qurun", "Pulsuz"]],
    widths=[5.6, 7.6, 3.0],
)

doc.add_heading("C. Ölkə üzrə ucuz təbiət və tarix", level=2)
bullet("**Qobustan, Yanardağ, Atəşgah** — giriş minimal (₼2–10), tələbəyə endirim.")
bullet("**Göygöl, Maralgöl, Şahdağ, Altıağac, İlisu, Xınalıq, Lahıc, Şəki, Qəbələ** — qoruq girişi ya pulsuz, ya çox ucuz.")
bullet("**Naxçıvan: Əlincə, Xanəgah, Duzdağ** — ən sərfəli tarix + dərmən turu.")
bullet("**Trekinq qrupları:** Facebook-da **\"Trekking Azerbaijan\"**, **\"Azərbaycanda gəzinti\"** qrupları — adambaşı ₼15–40.")
bullet("**Oflayn xəritə:** AllTrails (marşrut), 2GIS (şəhər üzrə pulsuz naviqasiya) — internet olmayan yerdə işləyir.")

para("Kimə uyğun: dostlarla → trekinq + qoruq  |  ailə ilə → Heydər Əliyev Mərkəzi + bulvar + kitabxana",
     bold=True, size=10, space_after=8)

page_break()

# =====================================================================
# 3. MEKANLAR
# =====================================================================
doc.add_heading("3.  Məkanlar: mənzərəli restoran, kofeşop və çay evləri", level=1)
para("Qiymət şkalası (1 nəfər üçün təxmini):  ₼ = 5–15 AZN   ·   ₼₼ = 15–35 AZN   ·   ₼₼₼ = 35+ AZN. "
     "Qiymətlər dəyişir — getməzdən əvvəl 2GIS-də yoxlayın.", italic=True, size=9.5, color=GREY)

make_table(
    ["Məkan (Bakı nümunəsi)", "Nə ilə fərqlənir", "Kimə uyğun", "Qiymət"],
    [["Dağüstü Park ətrafındaki çay bağları", "Şəhər panoraması + çay; səs-küy az", "Ailə, qonaq gətirmək", "₼–₼₼"],
     ["İçərişəhərdəki kiçik çay evləri", "Tarixi divarlar içində, otantik atmosfer", "Dostlar, turist", "₼"],
     ["Bulvar üzərindəki kafelər", "Dəniz mənzərəsi, gəzinti ilə birləşir", "Ailə, uşaqlarla", "₼–₼₼"],
     ["Yerli \"çay bağı\" tipli ucuz məkanlar", "Ən sərfəli: samovar çayı + qəlyanaltı", "Dostlarla uzun söhbət", "₼"],
     ["Region: Qəbələ / Şəki / İlisu bağ evləri", "Təbiət içində ev yeməyi", "Ailə, həftəsonu", "₼–₼₼"]],
    widths=[4.4, 4.4, 3.6, 3.8],
)

doc.add_heading("Məkan tapma formulu (hər şəhərdə eyni işləyir)", level=2)
numbered("**2GIS** → Restoran/Kafe → filtr: reytinq **4.5+**, şərhlərdə \"mənzərə / panorama\" axtarın.")
numbered("**Google Maps** → axtar: `scenic cafe [şəhər]` və ya `mənzərəli restoran`.")
numbered("**Instagram** → hashtag: `#[şəhər]kafe`, `#bakuview`, `#azerbaijanfood`.")
numbered("Şərhlərdə **\"qiymət\"** sözünü axtarın — real qiymətlər adətən orada yazılır.")
numbered("Yeni məkanı **iş günü, günorta** yoxlayın: qiymət və xidmət həftəsonundan fərqlənir.")

para("Şəhərinizə aid 3 məkanı bura yazın (əl ilə):", bold=True, space_after=2)
make_table(["Məkan", "Nə ilə fərqlənir", "Kimə uyğun", "Qiymət"],
           [["", "", "", ""], ["", "", "", ""], ["", "", "", ""]],
           widths=[4.4, 4.4, 3.6, 3.8])

page_break()

# =====================================================================
# 4. TEXNOLOGIYA VE IS IMKANLARI
# =====================================================================
doc.add_heading("4.  Texnologiya və iş imkanları", level=1)

doc.add_heading("A. Texnologiya xəbərləri — gündə 10 dəqiqəlik sistem", level=2)
para("Prinsip: bir dəfə abunə olursunuz, xəbər özü sizə gəlir. Hər gün sayt gəzmək lazım deyil.", italic=True, size=9.5, color=GREY)
make_table(
    ["Mənbə", "Növ", "Nə üçün"],
    [["TLDR", "E-poçt, gündəlik", "tldr.tech — 5 dəqiqəlik xülasə, ən səmərəli seçim"],
     ["The Batch (Andrew Ng)", "E-poçt, həftəlik", "deeplearning.ai — AI sahəsində ən etibarlı xülasə"],
     ["Ben's Bites", "E-poçt, gündəlik", "bensbites.com — AI, praktik tətbiqlər"],
     ["MIT Technology Review — The Download", "E-poçt, gündəlik", "Peşəkar texnologiya jurnalistikası"],
     ["Techmeme", "Sayt / RSS", "techmeme.com — günün əsas texnologiya xəbərləri bir səhifədə"],
     ["Import AI (Jack Clark)", "E-poçt, həftəlik", "AI siyasəti və elmi, dərin təhlil"],
     ["Google Alerts", "E-poçt, seçdiyiniz tezlik", "google.com/alerts — \"süni intellekt\", \"vakansiya [peşə]\" bildirişləri"],
     ["Feedly (RSS)", "App", "Hacker News, The Verge, Ars Technica bir yerdə"],
     ["YouTube: Fireship / Two Minute Papers", "Video", "5 dəqiqəlik texno xülasə, AI tədqiqatları"],
     ["lu.ma və Meetup", "Tədbir platforması", "\"[şəhəriniz] tech\" — pulsuz yerli tədbirlər, alert qurun"]],
    widths=[4.6, 3.6, 7.6],
)

doc.add_heading("B. İş elanları — bir dəfə qur, sonra özü gəlir", level=2)
make_table(
    ["Mənbə", "Link / axtarış", "Alert necə qurulur"],
    [["JobSearch.az  ✅ yoxlanıldı", "jobsearch.az (\"Təlimlər\" və \"Təcrübə proqramı\" bölmələri də var)",
      "\"Abunə – kateqoriyalar\" → seçilmiş kateqoriyalar e-poçtunuza gəlir"],
     ["Glorri  ✅ yoxlanıldı", "glorri.com → Vakansiyalar", "Şirkətlərin karyera səhifələrini izləyin"],
     ["LinkedIn Jobs", "linkedin.com/jobs", "Job alert: Entry level + şəhər + Daily/Weekly — ən vacib addım"],
     ["Dövlət qulluğu", "e-recruitment.gov.az", "Açıq vakansiyalar bölməsi + abunə"],
     ["Remote iş", "weworkremotely.com, remoteok.com, djinni.co, himalayas.app", "Hər birində e-poçt abunəliyi (subscription)"],
     ["Telegram kanalları", "\"Remote Jobs\", \"IT vakansiya\" kanallarını axtarın", "Kanala qoşulun, bildirişləri açın"],
     ["Google Alerts", "google.com/alerts", "`vakansiya [peşəniz] [şəhər]` → gündəlik"]],
    widths=[4.2, 5.6, 6.0],
)

doc.add_heading("C. Vaxtında görmək qaydası — 3 qat", level=2)
numbered("**LinkedIn alert** — gündəlik, \"Entry level\", 24 saat ərzində müraciət edin (elanın ilk 50 müraciətçisi içində olmaq lazımdır).")
numbered("**Telegram kanalları** — remote və yerli IT vakansiyaları adətən saytlardan əvvəl burada paylaşılır.")
numbered("**Google Alerts** — gündəlik e-poçt; heç bir saytı əl ilə yoxlamağa ehtiyac qalmır.")

doc.add_heading("D. Yerli texnologiya icmaları (networking = iş tapmağın 70 %-i)", level=2)
bullet("Google-da axtarın: **\"GDG Baku\"**, **\"Azerbaijan Developers Community\"**, **\"AWS User Group Baku\"**, **\"AI Azerbaijan\"**, **\"PyData Baku\"**.")
bullet("Bu icmaların tədbirləri **pulsuzdur**; vakansiyalar çox vaxt ilk olaraq orada elan olunur.")
bullet("Regionda yaşayırsınızsa: onlayn iştirak + ölkə üzrə böyük tədbirlərə (Bakıda) ildə 1–2 dəfə getmək kifayətdir.")

# =====================================================================
# 5. CANLI MELUMATLAR (avtomatik yenilenen)
# =====================================================================
page_break()
doc.add_heading("5.  Canlı məlumatlar — avtomatik yenilənən bölmə", level=1)

if not LIVE:
    para("Canlı data tapılmadı. Terminalda bunu işə salın:", bold=True)
    para("    python tools/fetch_live.py", color=LINK)
else:
    para("Mənbələr: Google News RSS (.az domenləri), jobsearch.az, RemoteOK, Arbeitnow. "
         "Son yenilənmə: **" + str(LIVE.get("generated_at", "—")) + "**", size=9.5)
    if LIVE.get("errors"):
        para("Xəbərdarlıq: bəzi mənbələr cavab vermədi → " + "; ".join(LIVE["errors"]),
             italic=True, size=9, color=GREY)

    if LIVE.get("news_az"):
        doc.add_heading("A. Azərbaycan xəbərləri", level=2)
        rows = []
        for x in LIVE["news_az"]:
            rows.append(["**" + str(x.get("title", ""))[:110] + "**",
                         str(x.get("source", ""))[:22],
                         "[aç](%s)" % (x.get("url") or x.get("link", ""))])
        make_table(["Başlıq", "Mənbə", "Link"], rows, widths=[10.2, 3.4, 2.4])

    if LIVE.get("jobs_az"):
        doc.add_heading("B. Yerli vakansiyalar (jobsearch.az)", level=2)
        rows = []
        for x in LIVE["jobs_az"]:
            rows.append(["**" + str(x.get("title", ""))[:80] + "**",
                         str(x.get("company", ""))[:26],
                         str(x.get("date") or x.get("published", "")) or "—",
                         "[aç](%s)" % x.get("url", "")])
        make_table(["Vakansiya", "Şirkət", "Tarix", "Link"], rows,
                   widths=[7.4, 4.4, 2.4, 2.2])

    if LIVE.get("jobs_remote"):
        doc.add_heading("C. Remote / beynəlxalq vakansiyalar", level=2)
        rows = []
        for x in LIVE["jobs_remote"]:
            rows.append(["**" + str(x.get("title", ""))[:70] + "**",
                         str(x.get("company", ""))[:22],
                         str(x.get("location", ""))[:20],
                         str(x.get("salary", ""))[:16],
                         "[aç](%s)" % x.get("url", "")])
        make_table(["Vəzifə", "Şirkət", "Lokasiya", "Maaş", "Link"], rows,
                   widths=[6.6, 4.0, 3.4, 2.2, 2.2])

    if LIVE.get("news_tech"):
        doc.add_heading("D. Texnologiya xəbərləri", level=2)
        rows = []
        for x in LIVE["news_tech"]:
            rows.append(["**" + str(x.get("title", ""))[:100] + "**",
                         str(x.get("source", ""))[:20],
                         "[aç](%s)" % (x.get("url") or x.get("link", ""))])
        make_table(["Başlıq", "Mənbə", "Link"], rows, widths=[10.6, 3.0, 2.4])

    if LIVE.get("learning"):
        doc.add_heading("E. Öyrənmə — pulsuz kurslar və sertifikatlar", level=2)
        rows = []
        for x in LIVE["learning"]:
            rows.append(["**" + str(x.get("title", ""))[:90] + "**",
                         str(x.get("company", ""))[:20],
                         str(x.get("salary", ""))[:14],
                         "[aç](%s)" % (x.get("url") or "")])
        make_table(["Nə", "Platforma", "Qiymət", "Link"], rows,
                   widths=[9.0, 3.4, 2.4, 2.2])

    if LIVE.get("places"):
        doc.add_heading("F. Məkanlar", level=2)
        rows = []
        for x in LIVE["places"]:
            rows.append(["**" + str(x.get("title", ""))[:80] + "**",
                         str(x.get("location", ""))[:16],
                         str(x.get("salary", ""))[:12],
                         "[xəritə](%s)" % (x.get("url") or "")])
        make_table(["Məkan", "Yer", "Qiymət", "Xəritə"], rows,
                   widths=[9.0, 3.2, 2.4, 2.4])

    para("Bu bölmə hər işə salındıqda yenidən yazılır — burada mətn əl ilə dəyişdirilmir.",
         italic=True, size=9, color=GREY)

# =====================================================================
# 6. HEFTELIK RUTIN
# =====================================================================
page_break()
doc.add_heading("6.  Həftəlik rutin — siyahını avtomatik yeniləyən hissə", level=1)
para("Bu cədvəl \"həmişə yenilənən\" hissədir: hər həftə 30–60 dəqiqə ayırın, siyahı özü təzələnir.",
     italic=True, size=9.5, color=GREY)
make_table(
    ["Gün", "İş", "Vaxt"],
    [["Bazar ertəsi", "TLDR oxu + 1 yeni texnologiyanı qeyd et", "10 dəq"],
     ["Çərşənbə axşamı", "LinkedIn alert yoxla, 2 vakansiyaya müraciət et", "10 dəq"],
     ["Çərşənbə", "1 pulsuz kurs modulunu bitir (freeCodeCamp / Microsoft Learn)", "45 dəq"],
     ["Cümə", "1 pulsuz məkana və ya muzeyə gedin", "1–2 saat"],
     ["Şənbə", "Ailə / dostlarla ucuz gəzinti planı (bölmə 2)", "yarım gün"]],
    widths=[3.4, 9.8, 2.6],
)

doc.add_heading("Yoxlama siyahısı (☐ üzərinə klikləyin — işarələnir)", level=2)
check("LinkedIn-də \"Job alert\" quruldu (gündəlik bildiriş)")
check("JobSearch.az-da kateqoriya abunəliyi aktivdir")
check("Google Alerts: 2 mövzu + 1 vakansiya açar sözü")
check("2 newsletter abunəliyi (TLDR + The Batch)")
check("1 pulsuz sertifikatlı kurs seçildi və başlandı")
check("Şəhərdə 1 pulsuz muzey/park ziyarət edildi")
check("Bölmə 3-dəki \"3 məkan\" cədvəli dolduruldu")

para("Qeyd: bu fayl hər gün yenidən yaradıldığı üçün buradaki işarələr sıfırlanır. "
     "Daimi qeyd aparmaq üçün **Sexsi-Komekci-Paneli-Sahsi.docx** faylını istifadə edin.",
     italic=True, size=9, color=GREY)

doc.add_heading("Növbəti yeniləmə üçün", level=2)
bullet("Qiymətlər, giriş haqqı və kurs qrafiki **dəyişkəndir** — hər bölmə ildə 2 dəfə yoxlanmalıdır.")
bullet("Bölmə 5 (canlı data) **avtomatik** yenilənir: `python tools/fetch_live.py` → "
       "`python tools/make_panel_docx.py`. Windows Task Scheduler ilə gündəlik avtomatlaşdırılıb.")
bullet("Mətn (bölmə 1–4, 6) `tools/make_panel_docx.py` faylında saxlanılır — dəyişiklikdən sonra "
       "skripti işə salmaq kifayətdir.")
bullet("Yoxlanılmış mənbələr (" + TODAY_AZ + "): jobsearch.az, Glorri, RemoteOK, Arbeitnow, "
       "Google News RSS. Dövlət saytları xarici sorğuları blokladığı üçün axtarış adı ilə verilmişdir.")

disable_spellcheck(doc)
linkify_document(doc)

try:
    doc.save(OUT_PATH)
    print("OK ->", OUT_PATH)
except PermissionError:
    alt = OUT_PATH.replace(".docx", "-YENI.docx")
    doc.save(alt)
    print("DIQQET: fayl Word-de aciqdir, kocurulmedi.")
    print("Yeni versiya buraya yazildi ->", alt)
