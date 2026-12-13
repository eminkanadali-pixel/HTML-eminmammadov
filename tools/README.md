# Şəxsi Köməkçi Paneli — texniki sənəd (v2.1)

> ⚠️ **Əsas istifadəçi təlimatı:** qovluğun kökündəki **`OXU-MENI.md`** faylına baxın.
> Bu fayl yalnız texniki detallar üçündür.

## 🆕 v2.1 — Stage 0/1 (təhlükəsizlik və uyğunluq)

```powershell
python -m unittest discover -s tests -v   # 30 test
python tools\make_site.py                  # təmiz deploy/index.html
python tools\notify_telegram.py --dry-run  # göndərmədən yoxla
```

- `tools/common.py` — təkrar funksiyalar (clean/http/date/dedupe/config/state).
- `tools/make_site.py` — şəxsi state-i çıxaran ictimai build.
- `tools/fetch_live.py` — **deprecated**; `_legacy/`-dəki köhnə pipeline arxivdir.
- Google News default **deaktiv** (`enable_google_news=false`).
- Remotive 6 saat interval; `jobsearch.az` robots yoxlaması.
- LAN server tokeni: `PANEL_TOKEN` env və ya `data\server_token.txt`.
- Ətraflı: `../SOURCE-COMPLIANCE.md`, `../docs/STAGE-0-1-REPORT.md`.

---

## Arxitektura (qısa)

```
sources.py (25+ mənbə)  →  fetch_all.py  →  panel.db (SQLite)
                                        →  live.json (snapshot)
                                        →  make_dashboard.py → Panel.html
                                        →  make_panel_docx.py → Word
                                        →  notify_telegram.py → telefon
server.py (port 8765)   →  API + Panel.html (canlı rejim)
```

| Skript | Vəzifəsi |
|---|---|
| `db.py` | SQLite qatı: items, state (ulduz/oxunmuş), runs, statistika |
| `sources.py` | 25+ mənbə registri + parserlər (RSS/JSON/HTML) + texno filtri |
| `fetch_all.py` | Bütün mənbələri çəkir, bal hesablayır, bazaya yazır |
| `server.py` | Lokal HTTP server + JSON API (`/api/items`, `/api/update`…) |
| `panel_template.html` | Panelin HTML/CSS/JS şablonu (`__SNAPSHOT__` yeri var) |
| `make_dashboard.py` | Şablon + live.json → `Panel.html` |
| `make_panel_docx.py` | Word sənədi (bölmə 1–6, A–F canlı cədvəllər) |
| `make_personal_docx.py` | Şəxsi qeyd faylı (bir dəfə yaradılır) |
| `notify_telegram.py` | Telegram xülasəsi (yalnız yeni elan olanda) |
| `tg_wizard.py` / `tg_setup.py` / `tg_status.py` | Telegram qurğusu və vəziyyət |
| `update.ps1` | Hamısını ardıcıl işlədir |
| `setup_task.ps1` | Task Scheduler qurğusu (`-Times "08:00,10:00,..."`) |
| `make_backup.py` | ZIP yedək (token çıxarılır) |
| `verify_docx.py` / `check_dashboard.py` | Yoxlama alətləri |

## Əsas komandalar

```powershell
python tools\fetch_all.py          # menbeleri cek
python tools\make_dashboard.py     # Panel.html yarat
python tools\server.py             # server (127.0.0.1:8765)
python tools\server.py --lan       # telefondan giris
python tools\make_panel_docx.py    # Word yenile
python tools\notify_telegram.py --test
powershell -File tools\update.ps1  # hamisi ardicil
powershell -File tools\setup_task.ps1 -Times "08:00,10:00,12:00"
```

---

## 📍 Haradan daxil olum?

**İki fayl var — ikisi də İş masasında:**

| Fayl | Nə üçün | Yenilənirmi? |
|---|---|---|
| **`Panel.html`** | 🌟 **Gündəlik istifadə**: brauzerdə açılan panel — axtarış, filtr, YENİ nişanı, qaranlıq/işıqlı rejim. Tam oflayn işləyir | ✅ Gündə 2 dəfə (09:00, 19:00) |
| `Sexsi-Komekci-Paneli.docx` | Çap / arxiv üçün Word sənədi | ✅ Gündə 2 dəfə |
| `Sexsi-Komekci-Paneli-Sahsi.docx` | **Sizin qeydləriniz**: şəhər, büdcə, checkbox işarələri, müraciət tarixçəsi | ❌ **Heç vaxt** |
| Telegram mesajı | Hər yeniləmədə telefona xülasə (qurulmalıdır) | ✅ Gündə 2 dəfə |

> ⚠️ Əsas faylda yazdıqlarınız hər gün silinir (fayl sıfırdan yaradılır). Ona görə şəxsi
> qeydləri **Sahsi** faylına yazın. Yeganə istisna: `data/config.json` → `"city"` dəyəri
> əsas faylda avtomatik doldurulur (hazırda `Tərtər`).

**1. Açmaq üçün:**
```
İş masası (Desktop) → "Sexsi-Komekci-Paneli.docx" → iki dəfə klik
```

**2. Yeniləmə qısayolu (əl ilə):** İş masasında `Paneli-Yenile.bat` → iki dəfə klik.

**3. Avtomatik yeniləməni idarə etmək:**
```
Win + R → taskschd.msc → Task Scheduler Library → SexsiKomekciPaneli-Yenile
```

**4. Jurnal:** `...\restoran-sayti\data\update.log`

**5. Ayarlar:** `...\restoran-sayti\data\config.json` (`city`, `job_keywords`, `news_queries_az`)

### ⚠️ Word açıq olsa nə olur?
Word faylı kilidləyir → güncəllənmə yazıla bilmir. Skript **dağılmır**:
- əsas fayl iş qovluğunda yenilənir, Desktop nüsxəsi keçirilmir (jurnalda qeyd olunur),
- ya da fayl açıqdırsa `...-YENI.docx` adı ilə yazılır.

**Tövsiyə:** axşam Word-ü bağlayın — səhər 09:00-da hər şey özü yenilənsin.

### 🖱️ Checkbox və yazı xanaları
- "☐" işarələri **real Word checkbox**-dur: üzərinə klikləyin → ☒ olur (Ctrl+Z ilə geri).
- Boş cədvəl xanalarına birbaşa yazmaq olar.
- **Qırmızı dalğalar söndürülüb** (`noProof`) — Azərbaycan sözləri "səhv" kimi işarələnmir.

---

Word faylı (`Sexsi-Komekci-Paneli.docx`) **statikdir** — öz-özünə yenilənə bilmir, çünki
`.docx` formatında canlı data bağlantısı yoxdur. Ona görə **faylı yenidən yaradan bir sistem**
qurulub: canlı data internetdən çəkilir → Word faylı hər dəfə yenidən yazılır.

## Necə işləyir

```
tools/fetch_all.py   →  data/live.json   (internetden canli data)
        ↓
tools/make_panel_docx.py  →  Sexsi-Komekci-Paneli.docx  (bolme 5 = canli data)
```

## 1) Bir kliklə yeniləmə

```powershell
powershell -ExecutionPolicy Bypass -File tools\update.ps1
```

Bu komanda ikisini ardıcıl işə salır və nəticəni `data/update.log` faylına yazır.

## 🤖 Telegram bildirişi — ən asan yol

**İş masasında `3-TELEGRAM-QURASDIR.bat` faylına iki dəfə klikləyin** — sehrbaz hər şeyi özü edir:

1. Tokeni yapışdırıb Enter basırsınız
2. Bot yoxlanılır, sizin **bot linkiniz** ekranda göstərilir
3. Linki telefondan açıb **START** basır və botun pəncərəsinə bir söz yazırsınız
4. Skript `chat_id`-ni **özü tapıb yazır** və **test mesajı** göndərir

### Əl ilə (istəsəniz)
```powershell
python tools\tg_setup.py        # token yoxla + bot linki + chat_id tap
python tools\tg_wizard.py       # interaktiv sehrbaz (terminalda)
python tools\notify_telegram.py --test   # test mesaji
```

⚠️ Tokeni `data/telegram.json`-a əl ilə yazsanız, **faylı saxladığınızdan əmin olun** (Ctrl+S).
Token formatı: `123456789:AAH...` (iki hissə, arada `:` işarəsi).

Bundan sonra hər yeniləmədə (09:00, 19:00) telefona xülasə gəlir: yeni vakansiyalar,
remote işlər, xəbərlər — hamısı kliklənə bilən linklərlə.

## 🖥 Panel.html — gündəlik istifadə

```
İş masası → "1-BASLA-PANEL.bat"  (və ya birbaşa Panel.html)
```

- **Axtarış**: `python`, `kofe`, `süni intellekt`... (canlı süzgəc)
- **Filtrlər**: Hamısı / Vakansiya (AZ) / Remote / Xəbər (AZ) / Xəbər (EN)
- **"yalnız YENİ"** — son yeniləmədən bəri əlavə olunanlar
- **Sıralama**: uyğunluğa / yeniliyə / tarixə görə
- **🌙 Rejim** — qaranlıq/işıqlı (seçim yadda saxlanılır)
- **🖨 Çap** — səhifəni çap və ya PDF kimi saxlamaq
- Tam **oflayn** işləyir: bütün data faylın içinə gömülüb (internet lazım deyil)
- Telefona köçürmək: faylı özünüzə göndərin (Telegram "Saved Messages") → telefonda açın

## ⏰ Cədvəl

```powershell
# her gun 09:00 ve 19:00
powershell -File tools\setup_task.ps1 -Times "09:00,19:00"

# bir vaxt
powershell -File tools\setup_task.ps1 -Time 09:00

# silmek
powershell -File tools\setup_task.ps1 -Remove
```

Yoxlama: `schtasks /Query /TN "SexsiKomekciPaneli-Yenile" /FO LIST`
Əl ilə test: `schtasks /Run /TN "SexsiKomekciPaneli-Yenile"`

⚠️ Şərt: kompüter həmin saatda **açıq** olmalıdır (və ya `-StartWhenAvailable` sayəsində
növbəti açılışda işə düşür). Kompüter sönülü olsa da işləməsini istəyirsinizsə → aşağıdaki bulud variantı.

## ☁️ Buludda (kompüter açıq olmasa da)

Google Sheets ilə:
1. `IMPORTXML` / `IMPORTHTML` ilə RSS-ləri çək:
   `=IMPORTXML("https://news.google.com/rss/search?q=texnologiya&hl=az&gl=AZ&ceid=AZ:az"; "//item/title")`
2. Google Sheets **avtomatik yenilənir** (hər saat).
3. Fayl → Yükləmə → `.docx` və ya `Fayl → Paylaş → PDF` ilə ixrac et.
4. Daha da avtomatik: **Apps Script** → `Triggers` → gündəlik işə sal → PDF-i e-poçtuna göndər.

## Nəyi hansı mənbədən çəkir

| Bölmə | Mənbə | Növ |
|---|---|---|
| Texnologiya xəbərləri (AZ) | Google News RSS (`.az` domenləri + kiril filtri) | RSS |
| Yerli vakansiyalar | jobsearch.az (server-side HTML) | scrape |
| Remote vakansiyalar | RemoteOK API, Arbeitnow API, Remotive API | JSON API |
| Qlobal texnologiya | Hacker News (Algolia API) | JSON API |

Mənbə cavab verməzsə, skript dayanmır — həmin bölmə boş qalır və `live.json` → `errors`
sahəsində qeyd olunur.

## Konfiqurasiya — `data/config.json`

```json
{
  "city": "Gence",
  "job_keywords": ["python", "data", "frontend", "qa", "proqram"],
  "news_queries_az": ["texnologiya", "süni intellekt"],
  "az_domains_only": true,
  "job_pages": 2,
  "max_news_az": 10,
  "max_news_global": 8,
  "max_jobs_az": 12,
  "max_jobs": 10,
  "timeout": 25
}
```

- `job_keywords` — sizin peşənizə uyğun sözlər (vakansiya filtri). **Ən vacib sazlama budur.**
- `news_queries_az` — xəbər axtarış sorğuları (Azərbaycan dilində yazın).
- `city` — başlıq səhifəsində istifadə olunur.

## Mətn hissəsini redaktə etmək

Bölmə 1–4 və 6-nın mətni `tools/make_panel_docx.py` faylındadır. Dəyişiklikdən sonra:

```powershell
python tools\make_panel_docx.py
```

## Fayllar

```
Panel.html                  # GUNDELIK PANEL (brauzer, oflayn)
Sexsi-Komekci-Paneli.docx   # cap / arxiv (Word)
Sexsi-Komekci-Paneli-Sahsi.docx  # sahsI qeydler (toxunulmur)
data/config.json            # ayarlar (siz redakte edirsiniz)
data/live.json              # son cekilen canli data
data/telegram.json          # bot token + chat_id (sizin doldurdugunuz)
data/history.jsonl          # gunluk statistika
data/update.log             # her yenilenmenin jurnalı
tools/fetch_all.py            # canli data ceken skript
tools/make_panel_docx.py    # Word faylini yaradan skript
tools/update.ps1            # bir klikle yenileme
tools/setup_task.ps1        # Task Scheduler qurgusu
tools/make_dashboard.py     # Panel.html yaradir
tools/make_personal_docx.py # sahsI qeyd fayli (bir defe)
tools/notify_telegram.py    # Telegram xulasesi
tools/tg_wizard.py          # interaktiv Telegram sehrbazi
tools/tg_setup.py           # token yoxla + chat_id tap
tools/tg_status.py          # Telegram veziyyeti (token maskelenmis)
tools/make_backup.py        # butun qovluqdan ZIP yedek (tokensiz)
tools/check_dashboard.py    # Panel.html yoxlamasi
tools/verify_docx.py        # Word fayllarinin butovluyu
```

## Nə qazandınız (qısa)

| Əvvəl | İndi |
|---|---|
| Word açırdınız, mətni özünüz axtarırdınız | **Panel.html**: axtarış + filtr + YENİ nişanı |
| Yeni elanı görmək üçün faylı açmalı idiniz | **Telegram** mesajı telefona gəlir |
| Elanın yeni olduğunu bilmirdiniz | `YENİ` nişanı + **uyğunluq balı** |
| Yazdıqlarınız hər gün silinirdi | Ayrıca **şəxsi fayl** heç vaxt dəyişmir |
| Gündə 1 dəfə yenilənirdi | **Gündə 2 dəfə** (09:00, 19:00) |

