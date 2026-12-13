# 📁 ŞƏXSİ KÖMƏKÇİ PANELİ — TAM TƏLİMAT (v2.1)

> **Arxitektura:** SQLite bazası + lokal server + JSON API + avtomatik yeniləmə
> **Mənbələr:** 25+ sayt · **Həcm:** 650+ elan · **Yenilənmə:** hər 2 saatda (08:00–22:00)
> **Qiymət:** 0 ₼ (domen, hostinq, abunəlik yoxdur)

---

## 🆕 v2.1 — Stage 0/1 (təhlükəsizlik, məxfilik, hüquqi uyğunluq)

- **Git + backup:** repo `main` budağında; tam yedək `YEDEKLER\Sexsi-Komekci-FULL-*.zip`.
  `git log --oneline` ilə tarixçəyə baxın.
- **Testlər:** `run-tests.bat` və ya `python -m unittest discover -s tests -v`
  (30 test: parserlər, DB, public sanitizer, server təhlükəsizliyi).
- **Google News deaktivdir:** `data/config.json` → `"enable_google_news": false`.
  Səbəb: Google News RSS yalnız şəxsi, qeyri-kommersiya feed reader üçündür.
- **Remotive limiti:** `"remotive_min_hours": 6` (gündə ≤4 sorğu).
- **Mənbə linkləri:** hər kartda kliklənən “Mənbə: X ↗” linki; `source_url` sahəsi.
- **İctimai build təmizdir:** `4-SAYT-HAZIRLA.bat` → `tools\make_site.py`.
  `deploy\index.html`-dən şəxsi `star/is_read/status`, şəhər və `places` çıxarılır;
  `public_excluded_sources` siyahısındakı mənbələr göstərilmir.
- **LAN token:** `5-SERVER-TELEFON.bat` ilə server `?token=...` tələb edir.
  Token `data\server_token.txt`-də (git-ə düşmür) və ya `PANEL_TOKEN` env-də.
- **`fetch_live.py` köhnəldi:** köhnə pipeline arxivdən çıxarılıb; `fetch_live.py` artıq
  birbaşa `fetch_all.py`-yə yönləndirən şimdir.
- **Sənədlər:** `SOURCE-COMPLIANCE.md`, `docs\STAGE-0-1-REPORT.md`,
  `docs\PUBLIC-PLATFORM-ARCHITECTURE.md`.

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

## 🖥 Panelin bölmələri (11 tab)

| Tab | Nə var | Say |
|---|---|---|
| **🏠 Ana Səhifə** | Hero, son xəbərlər, vakansiyalar, kurslar, statistika | — |
| **🗂 Bütün elanlar** | Bütün kateqoriyalar üzrə vahid siyahı | — |
| **📊 Xülasə** | Statistika kartları, 14 günlük qrafik, diqqətəlayiq elanlar, son yenilənmələr | — |
| **💼 İş · AZ** | jobsearch.az — 3 səhifə | ~43 |
| **🌍 Remote iş** | RemoteOK, Arbeitnow, Remotive, Jobicy, WeWorkRemotely | ~426 |
| **📰 Xəbər · AZ** | 8 AZ saytı (Report, APA, Lent, Media, Qafqazinfo, Sherg, Modern, Trend) | ~540 |
| **💻 Texno** | TechCrunch, Ars Technica, Verge, MIT, Engadget, Lobsters, HackerNoon, freeCodeCamp, HN + AZ texno | ~460 |
| **🎓 Öyrənmə** | 18 pulsuz sertifikatlı kurs (freeCodeCamp, Microsoft, Cisco, Technest, KOBİA...) | 18 |
| **📍 Məkanlar** | 12 yer (Tərtər, Bakı, regionlar) + Google Maps linki + qiymət | 12 |
| **📋 Müraciət** | CV göndərdim / cavab / müsahibə / imtina statusları | — |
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
tools/make_site.py  →  deploy/index.html (təmiz ictimai versiya)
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
| `POST /api/update` | Dərhal yeniləmə (🔄 düyməsi) — `X-Panel-Action: update` tələb olunur |
| `GET /api/health` | Serverin vəziyyəti (LAN-da token tələb edir) |

**Avtomatik başlanğıc:** `1-BASLA-PANEL.bat` serveri başladır və paneli açır.
İstəsəniz `Win+R` → `shell:startup` qovluğuna `1-BASLA-PANEL.bat`-ın qısayolunu qoyun.
Qeyd: köhnə sənədlərdə adı çəkilən `Panel-Server.vbs` faylı bu layihədə **yoxdur**.

---

## 📱 Telefondan istifadə

1. `5-SERVER-TELEFON.bat` işə salın — pəncərədə tokenli LAN ünvanı göstərilir
   (məs. `http://192.168.1.5:8765/?token=...`)
2. Telefon **eyni Wi-Fi**-da olsun
3. Həmin **tokenli** ünvanı telefonda açın; brauzer cookie yazacaq
4. Token `data\server_token.txt`-də saxlanılır; `PANEL_TOKEN` env ilə də verilə bilər

> ⚠️ Yalnız ev şəbəkəsində işləyir, internetə açıq deyil. Token olmadan
> `http://IP:8765` cavabı **401** olacaq.

---

## 🤖 Telegram

- Token/`chat_id`: `data/telegram.json` (artıq qurulub ✅) və ya
  `TELEGRAM_TOKEN` / `TELEGRAM_CHAT_ID` env dəyişənləri (env prioritetdir)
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
| `enable_google_news` | `false` — Google News RSS hüquqi səbəblə deaktiv |
| `remotive_min_hours` | Remotive üçün minimum interval (default 6 saat) |
| `public_excluded_sources` | İctimai build-dən çıxarılan mənbələr |
| `public_exclude_kinds` | İctimai build-dən çıxarılan kateqoriyalar (default `places`) |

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
| Server özü başlamır | `Win+R` → `shell:startup` → `1-BASLA-PANEL.bat` qısayolu olmalıdır |
| Port 8765 məşğuldur | `netstat -ano | findstr 8765` → prosesi dayandırın |
| Google News görünmür | Hüquqi səbəblə deaktivdir (`enable_google_news=false`) |
| Telefonda 401 | URL-də `?token=...` olmalıdır; token `data\server_token.txt`-dədir |
| Testlər | `run-tests.bat` (30 test) |

---

## 📂 Fayl strukturu

```
Sexsi-Komekci\
├─ 1-BASLA-PANEL.bat · 2-YENILE.bat · 3-TELEGRAM-QURASDIR.bat
├─ 4-YEDEK-AL.bat · 5-SERVER-TELEFON.bat · OXU-MENI.md
├─ run-tests.bat · requirements.txt · .gitignore · SOURCE-COMPLIANCE.md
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
├─ tests\             ← unittest dəsti (30 test)
├─ docs\              ← hesabat və arxitektura planı
└─ tools\
    ├─ common.py       ← ortaq utilitlər (HTTP, clean, config, state)
    ├─ db.py           ← SQLite qatı (source_url daxil)
    ├─ sources.py      ← 25+ mənbə + parserlər
    ├─ fetch_all.py    ← toplayıcı
    ├─ server.py       ← API server (LAN token + rate limit)
    ├─ make_dashboard.py · panel_template.html
    ├─ make_site.py    ← təmiz ictimai build
    ├─ make_panel_docx.py · make_personal_docx.py
    ├─ notify_telegram.py · tg_wizard.py · tg_setup.py · tg_status.py
    ├─ update.ps1 · setup_task.ps1 · make_backup.py
    └─ verify_docx.py · check_dashboard.py · show_live.py
```

---

## ✅ Yoxlama siyahısı

- [ ] `1-BASLA-PANEL.bat` → brauzerdə `127.0.0.1:8765` açılır, 11 tab görünür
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
`tools/_legacy/` qovluğu və köhnə dizayn cəhdləri təmizlənib (backup-da saxlanılır).

**Rəng kodu:** 💼 İş= mavi · 🌍 Remote= bənövşəyi · 📰 Xəbər= narıncı · 💻 Texno= firuzəyi · 🎓 Öyrənmə= yaşıl · 📍 Məkan= çəhrayı
