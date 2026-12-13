# 📁 ŞƏXSİ KÖMƏKÇİ PANELİ — TAM TƏLİMAT (v2.0)

> **Arxitektura:** SQLite bazası + lokal server + JSON API + avtomatik yeniləmə
> **Mənbələr:** 25+ sayt · **Həcm:** 650+ elan · **Yenilənmə:** hər 2 saatda (08:00–22:00)
> **Qiymət:** 0 ₼ (domen, hostinq, abunəlik yoxdur)

---

## 🚀 Qısayollar

| Qısayol | Nə edir |
|---|---|
| **`1-BASLA-PANEL.bat`** | Serveri başladır + paneli brauzerdə açır (əsas istifadə) |
| **`2-YENILE.bat`** | Bütün mənbələri əl ilə yeniləyir (~60 san) |
| **`3-TELEGRAM-QURASDIR.bat`** | Telefon bildirişi qurğusu (artıq qurulub ✅) |
| **`4-YEDEK-AL.bat`** | Bütün qovluğun ZIP yedəyi (tokensiz) |
| **`5-SERVER-TELEFON.bat`** | Telefondan giriş üçün server (eyni Wi-Fi) |

> 💡 Paneldə **🔄 Yenilə** düyməsi də var — bir kliklə yeniləyir.

---

## 🖥 Panelin bölmələri (8 tab)

| Tab | Nə var | Say |
|---|---|---|
| **📊 Xülasə** | Statistika kartları, 14 günlük qrafik, diqqətəlayiq elanlar, son yenilənmələr | — |
| **💼 İş · AZ** | jobsearch.az — 3 səhifə | ~30 |
| **🌍 Remote iş** | RemoteOK, Arbeitnow, Remotive, Jobicy, WeWorkRemotely | ~200 |
| **📰 Xəbər · AZ** | 8 AZ saytı (Report, APA, Lent, Media, Qafqazinfo, Sherg, Modern, Trend) | ~270 |
| **💻 Texno** | TechCrunch, Ars Technica, Verge, MIT, Engadget, Lobsters, HackerNoon, freeCodeCamp, HN + AZ texno | ~160 |
| **🎓 Öyrənmə** | 19 pulsuz sertifikatlı kurs (freeCodeCamp, Microsoft, Cisco, Technest, KOBİA...) | 19 |
| **📍 Məkanlar** | 12 yer (Tərtər, Bakı, regionlar) + Google Maps linki + qiymət | 12 |
| **⭐ Saxlanılan** | Ulduzla işarələdikləriniz | — |

### Panel funksiyaları
- **Axtarış** (`/` düyməsi) — başlıq, şirkət, mənbə, teqlər üzrə
- **Vaxt filtri** — son 1 saat / 6 saat / 24 saat / 3 gün / 7 gün / hamısı
- **"yalnız YENİ"** — son yeniləmədə əlavə olanlar (🆕 nişanı)
- **"yalnız ⭐"** — saxlanılanlar
- **Sıralama** — yenilik / tarix / uyğunluq balı
- **Uyğunluq balı** — vakansiyanın peşənizə (config açar sözləri) uyğunluğu
- **Oxunmuş/oxunmamış** — kliklədiyiniz solğunlaşır
- **⬇ CSV** — cari nəticələri Excel-ə ixrac
- **🌙 Rejim** — qaranlıq/işıqlı (yadda saxlanılır)
- **🖨 Çap** — PDFə çıxarış

---

## 🔄 Sistem necə işləyir

```
[08:00, 10:00, ... 22:00]  Task Scheduler
        ↓
tools/fetch_all.py  →  25+ mənbə  →  data/panel.db (SQLite)
        ↓
tools/make_dashboard.py  →  Panel.html (oflayn snapshot da içində)
        ↓
tools/make_panel_docx.py  →  Word sənədi (A–F bölmələri)
        ↓
tools/notify_telegram.py  →  telefona xülasə (yalnız yeni olanda)
```

**Server** (`tools/server.py`, port 8765) — paneli və API-ni verir:

| Endpoint | Nə edir |
|---|---|
| `GET /` | Panel.html |
| `GET /api/items?kind=&q=&hours=&new=&star=` | Süzülmüş elanlar |
| `GET /api/counts` | Bölmə üzrə saylar |
| `GET /api/stats` | 14 günlük statistika + son yenilənmələr |
| `POST /api/state` | Ulduz/oxunmuş vəziyyəti (bazada saxlanılır) |
| `POST /api/update` | Dərhal yeniləmə (🔄 düyməsi) |
| `GET /api/health` | Serverin vəziyyəti |

**Avtomatik başlanğıc:** `Panel-Server.vbs` — Windows açılanda server özü işə düşür (görünməz).
Yoxlamaq: brauzerdə `http://127.0.0.1:8765` açılır.

---

## 📱 Telefondan istifadə

1. `5-SERVER-TELEFON.bat` işə salın — pəncərədə LAN ünvanı göstərilir (məs. `http://192.168.1.5:8765`)
2. Telefon **eyni Wi-Fi**-da olsun
3. Həmin ünvanı telefonda açın

> ⚠️ Yalnız ev şəbəkəsində işləyir, internetə açıq deyil — təhlükəsizdir.

---

## 🤖 Telegram

- Token/`chat_id`: `data/telegram.json` (artıq qurulub ✅)
- Yalnız **yeni elan** olanda mesaj göndərir (spam yoxdur)
- Test: `python tools\notify_telegram.py --test`
- Məcburi göndərmə: `--force`
- Vəziyyət: `python tools\tg_status.py`

---

## ⚙️ Ayarlar

**`data/config.json`**

| Sahə | Təsiri |
|---|---|
| `city` | Panel başlığında görünür (hazırda **Tərtər**) |
| `job_keywords` | **Ən vacib** — uyğunluq balı və sıralama buna görə |
| `timeout` | Hər mənbə üçün gözləmə (san) |

**Kataloqlar** (əl ilə redaktə olunur):
- `data/learning.json` — kurslar (ad, link, sertifikat, səviyyə, qiymət)
- `data/places.json` — məkanlar (ad, xəritə linki, qiymət, kimə uyğun)

---

## 🆘 Problem və həlli

| Problem | Həll |
|---|---|
| Panel açılmır | `1-BASLA-PANEL.bat` — server başlayır, sonra brauzer |
| "Yenilə" düyməsi işləmir | Panel `file://` rejimindədir → `1-BASLA-PANEL.bat` ilə açın |
| Yeniləmə 60 san çəkir | Normaldır — 25 mənbə yoxlanılır |
| Baza böyüyüb | 45 gündən köhnə elanlar avtomatik silinir (ulduzlananlar qalır) |
| Xəbər gəlmir | `data\update.log` və paneldəki sarı xəbərdarlığa baxın |
| Word faylı yenilənmir | Word-də açıqdırsa bağlayın |
| Server özü başlamır | `Win+R` → `shell:startup` → `Panel-Server.vbs` olmalıdır |
| Port 8765 məşğuldur | `netstat -ano | findstr 8765` → prosesi dayandırın |

---

## 📂 Fayl strukturu

```
Sexsi-Komekci\
├─ 1-BASLA-PANEL.bat · 2-YENILE.bat · 3-TELEGRAM-QURASDIR.bat
├─ 4-YEDEK-AL.bat · 5-SERVER-TELEFON.bat · OXU-MENI.md
├─ Panel.html                     ← panel (oflayn da açılır)
├─ Sexsi-Komekci-Paneli.docx      ← çap/arxiv (A–F bölmələri)
├─ Sexsi-Komekci-Paneli-Sahsi.docx ← şəxsi qeydlər (toxunulmur)
├─ data\
│   ├─ panel.db        ← SQLite baza (əsas məlumat)
│   ├─ live.json       ← panel snapshot
│   ├─ config.json     ← ayarlar
│   ├─ learning.json   ← kurs kataloqu
│   ├─ places.json     ← məkan kataloqu
│   ├─ telegram.json   ← bot token
│   └─ update.log      ← jurnal
└─ tools\
    ├─ db.py           ← SQLite qatı
    ├─ sources.py      ← 25+ mənbə + parserlər
    ├─ fetch_all.py    ← toplayıcı
    ├─ server.py       ← API server
    ├─ make_dashboard.py · panel_template.html
    ├─ make_panel_docx.py · make_personal_docx.py
    ├─ notify_telegram.py · tg_wizard.py · tg_setup.py · tg_status.py
    ├─ update.ps1 · setup_task.ps1 · make_backup.py
    └─ verify_docx.py · check_dashboard.py · show_live.py
```

---

## ✅ Yoxlama siyahısı

- [ ] `1-BASLA-PANEL.bat` → brauzerdə `127.0.0.1:8765` açılır, 8 tab görünür
- [ ] Tabları dəyişəndə kartlar dəyişir
- [ ] Axtarışa `python` yazanda süzgəc işləyir
- [ ] 🔄 **Yenilə** düyməsi "Yenilənir..." göstərib bitir
- [ ] Ulduz ⭐ basanda saxlanılır (səhifə yenilənəndə də qalır)
- [ ] `http://127.0.0.1:8765/api/counts` JSON qaytarır
- [ ] Task Scheduler-də 8 vaxt görünür
- [ ] Telegram test mesajı gəlir
- [ ] Word faylında A–F bölmələri doludur

**Xatırlatma:** şəxsi qeydləri yalnız `Sexsi-Komekci-Paneli-Sahsi.docx`-ə yazın.


---

## 🎨 Dizayn

Bütün dizayn `tools/panel_template.html` faylının içindədir — `<style>` (CSS) və `<script>` (JS).
Dizaynı dəyişdikdən sonra mütləq yenidən generasiya edin:

```bat
python tools\make_dashboard.py
```

**Tema:** qara + yaşıl + qızılı (Wilson üslubu). Sağ üstdəki **☀ / 🌙** düyməsi ilə
işıqlı rejimə keçid var; seçim `localStorage`-da (`pk_theme`) saxlanılır.
`tools/_legacy/` içindəki köhnə dizayn faylları artıq istifadə olunmur.

**Rəng kodu:** 💼 İş= mavi · 🌍 Remote= bənövşəyi · 📰 Xəbər= narıncı · 💻 Texno= firuzəyi · 🎓 Öyrənmə= yaşıl · 📍 Məkan= çəhrayı
