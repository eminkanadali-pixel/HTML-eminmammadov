# Şəxsi Köməkçi 2.0 — Panel App

Bu qovluq mövcud `Panel.html`-in **paralel** modern versiyasıdır.
Köhnə panel (`HTML eminmammadov\Panel.html` və `server.py`) toxunulmadan qalır.

## Stack

- Backend: **FastAPI** + SQLite (mövcud `data/panel.db` read-only; `panel-app/data/app.db` state)
- Frontend: **Vue 3 + Vite + TypeScript**
- State: server SQLite (`app.db`) + localStorage fallback
- Yeni bölmələr: `data/opportunities/*.json` (rəsmi mənbələr)

## İşə salma

```powershell
# 1) Backend (port 8780)
cd C:\Users\Emin\Desktop\HTML eminmammadov\panel-app\backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8780

# 2) Frontend (port 5173)
cd C:\Users\Emin\Desktop\HTML eminmammadov\panel-app\frontend
npm install
npm run dev
```

Açın: `http://localhost:5173`

> İnkişaf mühiti, lokal AI (Ollama + Continue), pre-commit və yoxlama skriptləri:
> Bütün sənəd: **`../LAYIHE.md`** (repo kökü) · Tam yoxlama: `scripts\check.ps1` (repo kökündə).

## Testlər

```powershell
cd panel-app\backend
.\.venv\Scripts\python -m unittest discover -s tests -v   # 49 test (izolə state DB)

cd ..\frontend
npm test                                                   # 24 test
npm run typecheck
npm run build
npx playwright test                                        # 28 E2E (öz izolə serverləri)
```

Keyfiyyət:

```powershell
cd panel-app\frontend
npm run lint
npm run format:check

cd ..\backend
.\.venv\Scripts\ruff check app tests
.\.venv\Scripts\black --check app tests
```

CI: `.github/workflows/panel-app-ci.yml` — backend test/lint, frontend lint/typecheck/test/build, Playwright E2E.

## Sprint 2A+2B — UI pariteti (hazırda)

- **Bütün elanlar** tabı (all).
- **Dashboard**: 14 günlük qrafik + son yenilənmələr.
- **Müraciət** tabı: status (CV / cavab / müsahibə / imtina).
- **Oxunmuş/oxunmamış** vəziyyəti + “Hamısını oxu”.
- Vaxt filtri: 1 saat / 6 saat / 24 saat / 7 gün.
- Sıralama: ən yeni / uyğunluq balı.
- “Yalnız YENİ” və “oxunmamış” filtrləri.
- **Pagination**: “Daha çox yüklə”.
- **Status tarixçəsi** (tarix + item).
- CSV ixracı və çap (print CSS).
- Dark/light mode (yadda saxlanılır).
- **Command palette**: `Ctrl/Cmd+K` (tablar, yenilə, tema, axtarış).
- Mobil responsive.

## Sprint 2D — data dərinləşdirməsi

- Xaricdə iş: `employment_type`, `visa_sponsorship`, `salary`.
- Xaricdə təhsil: `tuition`, `scholarship_type`, `level_summary`.
- Hər opportunity: `status`, `verified`, `last_checked`.
- Filtrlər: ölkə, səviyyə, maliyyə, dil, iş növü, viza, kateqoriya.
- **Ətraflı modal**: bütün sahələr, rəsmi səhifə, mənbə, ulduz.
- `archived` statuslu mənbələr API-dən çıxarılır.
- Uydurma son tarix/maaş yoxdur; naməlum dəyərlər `Varies` / `—`.

## Sprint 2E — sağlamlıq və yedək

- `GET /api/opportunity-health` — aktiv / 7 gündə bitən / vaxtı keçmiş / arxiv / təsdiqli sayları.
- Dashboard-da **Mənbə sağlamlığı** paneli.
- Vaxtı keçmiş (`deadline < bugün`) opportunity-lər API-dən avtomatik çıxarılır.
- `app.backup` modulu — SQLite `backup()` ilə konsistent nüsxə + manifest, token/secret yoxdur.
- `panel-app\YEDEK-AL.bat` — yedəyi `Desktop\YEDEKLER`-ə yazır.
- Backend testləri izolə edilmiş state DB ilə işləyir (`PANEL_APP_DB`), real `app.db`-yə toxunmur.

## Sprint 2F — axtarış, deadline və avtomatik yedək

- Opportunity bölmələrində **yerli axtarış** (`.opp-search`): proqram, ölkə, sahə, dil.
- **“Yalnız təsdiqli”** və **“7 gündə bitən”** keçidləri + **Sıfırla** düyməsi.
- **Deadline badge**: `Son gün`, `Sabah bitir`, `N gün qaldı`; `deadline` ISO deyilsə və ya `Varies`-dirsə nişan göstərilmir (uydurma tarix yoxdur).
- Modalda son tarix + izah (`2026-06-15 (5 gün qaldı)`).
- `GET /api/opportunities` yeni parametrlər: `verified=true`, `deadline_days=7`.
- Gündəlik yedək: `tools\setup-backup-task.ps1` → Task Scheduler tapşırığı **PanelApp-Yedek** (gündə 21:00, `-StartWhenAvailable`).
- Yedəyi silmək: `Unregister-ScheduledTask -TaskName "PanelApp-Yedek" -Confirm:$false`.

## Sprint 2G — təsdiqlənmiş deadline məlumatı

- Yalnız **rəsmi səhifədən** təsdiqlənən tarixlər əlavə olunub (bax `../LAYIHE.md`).
- **Eiffel**: `2027-01-06` (Campus France rəsmi səhifəsi).
- **Chevening** (yeni) və **CGS-D** (yeni) kartları; **Vanier** arxivləşdirilib (rəsmi olaraq bağlanıb).
- Erasmus Mundus, MEXT, Fulbright, DAAD, Pearson → `deadline_note` + `deadline_url`.
- Tarix yoxdursa kartda **“Rəsmi səhifədə yoxla ↗”**; modalda **Tarix qeydi / Tarix yoxlanıb / Rəsmi tarixlər**.
- `deadline_days=30` filtri artıq real nəticə verir (Eiffel).

## Sprint 2H — tarix təzəliyi və yeni proqramlar

- **KAUST** (`edu-kaust`, 2027-01-03), **EPFL** (`edu-epfl`, 2026-12-15), **Türkiye Bursları** (rəsmi calendar linki).
- `deadline_checked` 30 gündən köhnədirsə kartda **“Yenilənmə lazımdır”** nişanı; dashboard-da sayğac.
- `GET /api/deadline-report` + `tools/deadline_report.py` — köhnəlmiş/keçmiş/tarixsiz kartlar hesabatı.
- Yenilənmə qaydası: `docs/DEADLINE-UPDATE.md`.

## Sprint 2I — UI/UX cilası

- Axtarış **250 ms debounce** (hər vuruşda API sorğusu yox).
- **Sıx/geniş rejim** düyməsi (yadda saxlanılır), çap üçün başlıq (`print-head`).
- **`/`** klaviatura qısayolu axtarışa fokus edir; `Ctrl/Cmd+K` palette qalır.
- `role="tablist"`/`aria-selected`, `focus-visible`, `prefers-reduced-motion`.
- 360 px viewport üçün E2E testi.

## Sprint 2J — mənbə məlumatının tamamlanması

- 15 kart üçün rəsmi səhifə yoxlanıldı → `deadline_checked` + `deadline_note` (`../LAYIHE.md`).
- **Düzəliş:** `edu-study-europe` əvvəl kommersiya kataloquna (`studyineurope.eu`) bağlı idi →
  indi **European Commission** rəsmi portalı (`education.ec.europa.eu/study-in-europe`).
- **Stale: 20 → 5** (`edu-educationusa`, `edu-canada`, `edu-cci`, `job-germany`, `job-uk`).
- Yoxlanıla bilməyənlər: JS-render (836 B / 5.5 KB), HTTP 403, Radware, HTTP 503 — tarix **uydurulmadı**.

## Sprint 3A — lokal autentifikasiya

- `PANEL_APP_PASSWORD` env və ya `data/auth.json` (PBKDF2-SHA256, 200k iterasiya) → `/api/*` qorunur.
- `POST /api/auth/login|logout`, `GET /api/auth/status`; HMAC imzalı `panel_session` cookie (HttpOnly, 12 saat).
- Login rate limit: 60 saniyədə 5 cəhd → `429`.
- Frontend: giriş ekranı (`LoginView`), çıxış düyməsi, 401 → avtomatik giriş ekranına qayıdış.
- Parol təyin etmək: `PAROL-TEYIN.bat` və ya `tools/set_password.py` (silmək: `--clear`).
- Default: parol yoxdursa auth **söndürülüb** (mövcud iş axını pozulmur).
- Təlimat: `../LAYIHE.md`.

## Sprint 3B — Cloudflare Tunnel (pulsuz ictimai URL)

- `tools/install_cloudflared.ps1` — rəsmi `cloudflared.exe`-i `tools\bin\`-ə yükləyir (admin yox).
- `tools/tunnel.ps1` + `TUNEL-BASLAT.bat` — quick tunnel (`*.trycloudflare.com`).
- **Təhlükəsizlik qapısı:** parol təyin edilməyibsə tunel **açılmır** (`exit 2`).
- Skript dayanıqlıdır: boş log, xəta, Ctrl+C və bağlanma zamanı `cloudflared` mütləq dayandırılır.
- İlk yoxlama `000`/`502` göstərə bilər — edge 1–2 dəqiqə içində hazır olur.
- Real test (müvəqqəti backend + parol): public root 200, girişsiz `/api/counts` 401,
  yanlış parol 401, düzgün parol 200, girişdən sonra `/api/counts` 200.
- Təlimat: `../LAYIHE.md`.

## Sprint 3C — “həmişə işlək” + PWA + Telefon

- **Bir proses rejimi:** `PANELI-BASLAT.bat` → FastAPI həm API, həm saytı verir (`http://127.0.0.1:8780`);
  Vite lazım deyil, frontend lazım olsa avtomatik build olunur.
- **Watchdog:** `tools/watchdog.ps1` — 60 s-dən bir yoxlayır, backend düşərsə yenidən başladır
  (`data/watchdog.log`). Real test: backend öldürüldü → ~9 saniyədə bərpa olundu.
- **Avtomatik başlama:** `tools/setup-autostart.ps1` → Task Scheduler `PanelApp-AutoStart`
  (istifadəçi daxil olanda işləyir; admin tələb etmir). Silmək: `-Remove`.
- **PWA:** `manifest.webmanifest`, `icon.svg`, theme/apple meta teqləri — telefonda “Ana ekrana əlavə et”.
- **Tailscale:** `TAILSCALE-QURASDIR.bat` — quraşdırma + təlimat. Sabit HTTPS ünvan üçün:
  `tailscale serve --bg 8780` → `https://<cihaz>.<tailnet>.ts.net`.
- **Variantların müqayisəsi:** `../LAYIHE.md`.

## Sprint 4A — yeni dizayn sistemi (v2)

- **Sidebar naviqasiya** (desktop) + üfüqi tab-lar (mobil), sticky topbar (blur).
- **Yeni rəng/ölçü tokenləri**: zümrüd + qızılı, 5 radius, 2 kölgə, gradient hero/kart.
- **Yenidən yazılmış komponentlər**: kartlar (hover lift + accent xətti), chip-lər, status/ulduz,
  modal (blur backdrop), command palette, login (iki sütun), boş vəziyyətlər.
- **Dashboard**: hero + CTA, 4×2 stat kartı, mənbə sağlamlığı, gradient chart, runs cədvəli.
- **CSS modullara bölündü**: `main.css`, `layout.css`, `components.css`, `views.css`.
- **Mobil**: tab scroll-snap + fade, ikon-only refresh (≤560px), 360px overflow testi.
- Sənəd: `../LAYIHE.md`.

## Sprint 4B — mühəndislik səviyyəsi (backend + frontend)

- **Backend qatlı arxitektura**: `config.py`, `schemas.py` (Pydantic), `security.py`, `errors.py`,
  `middleware.py` (request-id, təhlükəsizlik başlıqları, body limiti), `routers/*` (6 router).
- **Vahid xəta formatı** (`detail` + `error{code,message,request_id}`), `X-Request-ID` hər cavabda.
- **Structured log**: `GET /api/health -> 200 12.3ms rid=...`.
- **Kataloq keşi** (mtime əsaslı) — hər sorğuda JSON disk oxunması aradan qalxdı.
- **Frontend**: `api/http.ts` (ApiError, timeout, request-id), `composables/` (theme, density, hash route),
  `AppSidebar` / `AppTopbar` / `CommandPalette` komponentləri, **hash routing** (`#/all`).
- **Testlər**: backend **49**, frontend **24** (komponent + hash + lib), E2E **28**.
- Sənəd: `../LAYIHE.md`.

## API

- `GET /api/health`
- `GET /api/counts`
- `GET /api/items?kind=jobs_az&q=&limit=200&hours=&new=&status=&offset=`
- `GET /api/opportunities?kind=job|education&country=&level=&funding=&language=&employment=&visa=&category=&q=&verified=&deadline_days=`
- `GET /api/state` / `POST /api/state` (ulduz/oxunmuş/status; item JSON ilə)
- `GET /api/status-history`
- `GET /api/opportunity-health`
- `GET /api/deadline-report?max_age_days=30`
- `POST /api/update` (`X-Panel-Action: update`; fetch_all + make_dashboard + make_site)
- `GET /api/stats` (stats + runs)
- `GET /api/meta`
- `GET /docs` — FastAPI Swagger

## Yeni bölmələr

- **Xaricdə iş** — EURES, USAJOBS, Canada Job Bank, Make it in Germany, JET, UK Find a job, Sweden, Finland.
- **Xaricdə təhsil** — EducationUSA, Study in Canada, Erasmus Mundus, DAAD, Campus France, Study in NL/SE/JP/FI/NO, MEXT, JASSO, Fulbright, Vanier, Pearson, Eiffel, Erasmus+, CCI.

Bütün kartlarda **rəsmi mənbə** linki var. Fərdi vakansiya məlumatı hələ əlavə edilmir; yalnız rəsmi portal/proqram kataloqudur.

## Verilənlərin bütövlüyü

- Backend testləri state DB-ni `PANEL_APP_DB` env dəyişəni ilə müvəqqəti fayla yönləndirir; real `panel-app/data/app.db` dəyişmir.
- E2E (`npx playwright test`) öz backend-ini (8790) və frontend-ini (5174) qaldırır; state DB `backend/tests/.e2e/app.db`-dir və hər run-da sıfırlanır. Real `app.db`-yə toxunmur.
- Artıq işləyən serverlərə qarşı test etmək üçün: `E2E_BASE_URL=http://127.0.0.1:5173 npx playwright test`.
- Yedək: `python -X utf8 -m app.backup` və ya `panel-app\YEDEK-AL.bat`; ZIP bütövlüyü yoxlanılır, `manifest.json` yazılır.

## Vacib

- Köhnə panelin DB-si yalnız **oxunur** (`mode=ro`).
- Ulduz/oxunmuş/status serverdə (`panel-app/data/app.db`) saxlanılır; localStorage fallback-dır.
- `panel-app\YEDEK-AL.bat` ilə yedək almaq olar.
- Domen/hostinq/deploy yoxdur.
- `platform/` (ictimai Django layihəsi) P0 kimi arxivlənib; əsas məqsəd HTML panelidir.
