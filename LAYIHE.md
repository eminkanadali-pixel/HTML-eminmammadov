# Şəxsi Köməkçi 2.0 — Layihə Sənədi (tək mənbə)

> Bu fayl layihə haqqında **yeganə əsas sənəd**dir. Köhnə sprint hesabatları, araşdırma
> sənədləri və digər qeydlər buraya birləşdirilib, orijinalları silinib.
> Son yenilənmə: **2026-12-13**

## 0. Qısa status

| Göstərici | Dəyər |
|---|---|
| Məhsullar | 1) Köhnə HTML panel (`Panel.html`, `:8765`) 2) Yeni panel (`panel-app/`, `:8780` / `:5173`) |
| Backend | FastAPI (Python 3.12), qatlı arxitektura |
| Frontend | Vue 3 + Vite + TypeScript, hash routing, PWA manifest |
| Data | SQLite (`data/panel.db` read-only + `panel-app/data/app.db` state) + JSON kataloq |
| Auth | PBKDF2 parol + HMAC sessiya cookie (lokal) |
| Testlər | Backend **49**, frontend **24**, E2E **28** |
| Uzaq giriş | Tailscale serve: `https://desktop-0ibvoqi.tail9c9339.ts.net` (tailnet only) |
| Lokal AI | Ollama 0.40.22 + Qwen2.5-Coder 1.5B/3B (100% GPU, 2048 ctx) |

## 1. Qovluq strukturu (sayt faylları necə saxlanılır)

```
HTML eminmammadov/            ← Desktop\HTML eminmammadov (əvvəl: Layihə-şəxsi köməkçi)
├─ LAYIHE.md                  ← bu sənəd (tək mənbə)
├─ OXU-MENI.md                ← köhnə HTML panelin qısa təlimatı
├─ Panel.html                 ← köhnə şəxsi panel (statik, 305 KB)
├─ 1-BASLA-PANEL.bat …        ← köhnə panelin işə salma skriptləri
├─ run-tests.bat              ← köhnə panel testləri (30 unittest)
├─ data/                      ← KÖHNƏ panel məlumatları (toxunulmaz)
│  ├─ panel.db                ← SQLite: items, state, runs (read-only istifadə)
│  ├─ live.json, history.jsonl, config.json, telegram.json, update.log
├─ tools/                     ← KÖHNƏ panel alətləri (fetch, dashboard, site, server…)
├─ tests/                     ← köhnə panel testləri + fixture-lar
├─ deploy/                    ← köhnə panelin statik snapshot-ı (make_site çıxışı)
├─ docs/                      ← yalnız bu sənədə keçid (köhnə hesabatlar silinib)
├─ scripts/                   ← repo səviyyəli skriptlər
│  ├─ bootstrap.ps1           ← sıfırdan qurulum (venv, npm, Playwright, hooks)
│  ├─ dev.ps1                 ← paneli başlatma (prod / -Dev)
│  ├─ check.ps1               ← tam keyfiyyət qapısı
│  └─ ai.ps1                  ← Ollama server + modellər
├─ .vscode/                   ← settings, extensions, launch, tasks
├─ .editorconfig, .pre-commit-config.yaml
└─ panel-app/                 ← YENİ panel (əsas inkişaf)
   ├─ PANELI-BASLAT.bat       ← bir proses rejimi (:8780)
   ├─ PAROL-TEYIN.bat         ← parol: gizli / görünən / təsadüfi / sil
   ├─ TUNEL-BASLAT.bat        ← Cloudflare quick tunnel (parol qapısı ilə)
   ├─ TAILSCALE-QURASDIR.bat  ← Tailscale quraşdırma + təlimat
   ├─ YEDEK-AL.bat            ← konsistent yedək (SQLite + JSON)
   ├─ start.ps1               ← dev: backend + Vite
   ├─ backend/
   │  ├─ .venv/               ← asılılıqlar (git-ə düşmür, 126 MB)
   │  ├─ requirements.txt / requirements-dev.txt
   │  ├─ app/
   │  │  ├─ main.py           ← app factory + middleware sırası
   │  │  ├─ config.py         ← Settings (env-driven)
   │  │  ├─ schemas.py        ← Pydantic modelləri
   │  │  ├─ security.py       ← login rate limit
   │  │  ├─ errors.py         ← ApiError + handler-lər
   │  │  ├─ middleware.py     ← request-id, log, headers, body limit
   │  │  ├─ logging_ctx.py    ← request-id contextvar
   │  │  ├─ routers/          ← health, items, opportunities, state, auth, admin
   │  │  ├─ repository.py     ← SQLite + JSON + state DB + keş
   │  │  ├─ auth.py           ← PBKDF2 + HMAC sessiya
   │  │  └─ backup.py         ← yedək modulu
   │  └─ tests/               ← 49 test (unittest/pytest)
   ├─ frontend/
   │  ├─ src/
   │  │  ├─ App.vue           ← orkestrasiya (state, auth, meta)
   │  │  ├─ api/http.ts       ← mərkəzi fetch + ApiError + request-id
   │  │  ├─ api/client.ts     ← tipli endpoint funksiyaları
   │  │  ├─ composables/      ← useUi (theme/density), useHashRoute
   │  │  ├─ components/       ← AppSidebar, AppTopbar, CommandPalette, kartlar
   │  │  ├─ views/            ← Dashboard, Items, Opportunities, Starred, Login
   │  │  ├─ lib/              ← filter, dates, url
   │  │  ├─ styles/           ← main, layout, components, views (4 CSS modul)
   │  │  └─ types.ts
   │  ├─ tests/               ← 24 Vitest testi (lib + hash + komponent)
   │  ├─ e2e/app.spec.ts      ← 14 ssenari × desktop/mobile = 28
   │  ├─ dist/                ← prod build (8780 bunu verir)
   │  └─ package.json         ← `npm run check` daxil
   ├─ data/
   │  ├─ app.db               ← state: ulduz/oxunmuş/status + tarixçə
   │  ├─ opportunities/*.json ← xaricdə iş/təhsil kataloqu (mənbə ilə)
   │  ├─ auth.json            ← parol hash-i (git-ə düşmür)
   │  ├─ session_secret       ← sessiya imza açarı (git-ə düşmür)
   │  └─ watchdog.log, panel.err ← runtime loglar
   ├─ tools/                  ← set_password, deadline_report, tunnel, watchdog,
   │                            setup-autostart, setup-backup-task, install_*
   └─ docs/                   ← köhnə sprint sənədləri silinib (bu fayla birləşdirilib)
```

## 2. İşə salma və ünvanlar

### Gündəlik

```powershell
cd C:\Users\Emin\Desktop\HTML eminmammadov
scripts\dev.ps1              # bir proses: http://127.0.0.1:8780
scripts\dev.ps1 -Dev         # + Vite: http://localhost:5173
```

və ya `panel-app\PANELI-BASLAT.bat` (backend-i qaldırır, brauzeri açır).

### Ünvanlar

| Nə | Ünvan | Qeyd |
|---|---|---|
| Yeni panel (prod) | **http://127.0.0.1:8780** | FastAPI həm API, həm `dist` verir |
| Yeni panel (dev) | http://localhost:5173 | Vite + proxy → 8780 |
| API sənədi | http://127.0.0.1:8780/docs | Swagger |
| Telefon (Tailscale) | **https://desktop-0ibvoqi.tail9c9339.ts.net** | `tailscale serve --bg 8780` |
| Köhnə HTML panel | http://127.0.0.1:8765 | toxunulmayıb |
| Ollama API | http://127.0.0.1:11434 | lokal AI |

### Skriptlər

| Skript | Nə edir |
|---|---|
| `scripts\bootstrap.ps1` | venv + pip + npm ci + Playwright + pre-commit (sıfırdan) |
| `scripts\check.ps1` | Ruff→Black→49 test→ESLint→Prettier→TS→24 test→build→28 E2E |
| `scripts\check.ps1 -Quick` | yalnız lint + typecheck (E2E/build olmadan) |
| `scripts\ai.ps1` | Ollama server yoxla/başlat, modelləri göstər |
| `panel-app\PAROL-TEYIN.bat` | parol: 1 gizli · 2 görünən · 3 təsadüfi · 4 sil |
| `panel-app\YEDEK-AL.bat` | SQLite backup() + kataloq → `Desktop\YEDEKLER` |
| `panel-app\TUNEL-BASLAT.bat` | quick tunnel (parolsuz açmır) |
| `panel-app\TAILSCALE-QURASDIR.bat` | Tailscale quraşdırma + növbəti addımlar |

Avtomatik: Task Scheduler `PanelApp-AutoStart` (watchdog, girişdə) və `PanelApp-Yedek`
(gündəlik yedək, 21:00). Silmək: `tools\setup-autostart.ps1 -Remove`.

## 3. Backend arxitekturası

### Qatlar

| Fayl | Vəzifə |
|---|---|
| `main.py` | `create_app()`: CORS → RequestContext → BodyLimit → auth_guard → router-lər → static |
| `config.py` | `Settings` (frozen dataclass): origins, login limit, update interval, body limit, log səviyyəsi |
| `schemas.py` | Pydantic: `StateUpdate` (Literal sahələr), `LoginRequest`, `HealthResponse`, `ErrorResponse` |
| `security.py` | IP əsaslı login rate limit (`LOGIN_ATTEMPTS`, `login_allowed`) |
| `errors.py` | `ApiError` + HTTPException/Validation/500 handler-ləri |
| `middleware.py` | request-id, structured log, `X-Request-ID`, CSP/nosniff/frame/referrer/COOP, body limit |
| `routers/*` | health, items, opportunities, state, auth, admin |
| `repository.py` | SQLite read-only, JSON kataloq (mtime keşi), state DB, deadline report |
| `auth.py` | PBKDF2-SHA256 (200k) + HMAC imzalı sessiya (12 saat) |
| `backup.py` | `sqlite3 backup()` + opportunity JSON → ZIP + manifest |

### Sorğu axını

```
Client → CORS → RequestContext(rid, log) → BodyLimit → AuthGuard → Router
                          ↓
                Error handlers (ApiError / HTTPException / 422 / 500)
```

- Hər cavabda `X-Request-ID` (gələn başlıq təkrar istifadə olunur).
- Xəta formatı: `{"detail": "...", "error": {"code","message","request_id"}}`.
- Body limiti: `PANEL_MAX_BODY_BYTES` (default 1 MB) → `413 body_too_large`.

### Env dəyişənləri

| Dəyişən | Default | Təyinat |
|---|---|---|
| `PANEL_ALLOWED_ORIGINS` | localhost:5173/4173/8780 | CORS |
| `PANEL_LOGIN_LIMIT` / `PANEL_LOGIN_WINDOW` | 5 / 60 s | login limiti |
| `PANEL_UPDATE_MIN_INTERVAL` | 30 s | `/api/update` tezliyi |
| `PANEL_MAX_BODY_BYTES` | 1 000 000 | body limiti |
| `PANEL_LOG_LEVEL` | INFO | log |
| `PANEL_APP_PASSWORD` | — | parol (env prioritet) |
| `PANEL_APP_DB` | `panel-app/data/app.db` | state DB |
| `PANEL_APP_AUTH_FILE` | `panel-app/data/auth.json` | parol faylı |
| `PANEL_APP_SECRET` | `data/session_secret` | sessiya imzası |

### Keş

`load_opportunities()` JSON fayllarını **mtime** ilə keşləyir; fayl dəyişməyəndə disk oxunmur.
`clear_catalog_cache()` test/əl ilə yeniləmə üçün.

## 4. API

| Metod | Yol | Təsvir |
|---|---|---|
| GET | `/api/health` | status, DB, data vaxtı, opportunity sayı |
| GET | `/api/counts` | kateqoriya sayları (+ `all`, `applied`, xaricdə) |
| GET | `/api/items` | `kind,q,hours,new,star,status,limit,offset` |
| GET | `/api/stats` | 14 günlük statistika + son run-lar |
| GET | `/api/opportunities` | `kind,q,country,level,funding,language,employment,visa,category,verified,deadline_days` |
| GET | `/api/opportunity-health` | aktiv/bitən/vaxtı keçmiş/arxiv/stale |
| GET | `/api/deadline-report` | `max_age_days` — tarix təzəliyi hesabatı |
| GET | `/api/meta` | filtr dəyərləri (ölkə, dil, kateqoriya…) |
| GET | `/api/state` / POST | ulduz/oxunmuş/status (POST body: `StateUpdate`) |
| GET | `/api/status-history` | status dəyişiklikləri |
| POST | `/api/auth/login` | `{password}` → `panel_session` cookie |
| GET | `/api/auth/status` | `{required, authenticated}` |
| POST | `/api/auth/logout` | cookie silir |
| POST | `/api/update` | `X-Panel-Action: update` + origin + 30 s limit |

`/api/*` (auth istisna) parol qoyulubsa sessiya tələb edir → `401 Giriş tələb olunur`.

## 5. Frontend arxitekturası

| Fayl | Vəzifə |
|---|---|
| `api/http.ts` | `request()`: `ApiError` (status/kod/request-id), 20 s timeout (AbortController), `credentials: same-origin`, `X-Request-ID` |
| `api/client.ts` | tipli endpoint funksiyaları (items, opportunities, state, auth, update) |
| `composables/useUi.ts` | `useTheme()` (`body.light`), `useDensity()` (`body.compact`) + localStorage |
| `composables/useHashRoute.ts` | tab ↔ URL: `#/home`, `#/abroad_jobs`; geri/irəli + deep link |
| `components/AppSidebar.vue` | brend, tab-lar, count badge-ləri, status |
| `components/AppTopbar.vue` | başlıq, axtarış, yenilə/tema/sıx/çıxış; `focusSearch()` |
| `components/CommandPalette.vue` | Ctrl+K; öz ↑↓/Enter/Esc idarəsi; `.palette-*` sinifləri |
| `components/ItemCard.vue` | elan kartı: kind, tarix, meta, status, ulduz, mənbə |
| `components/OpportunityCard.vue` | xaricdə iş/təhsil kartı: deadline badge, rəsmi link, Ətraflı |
| `views/DashboardView.vue` | hero + KPI + mənbə sağlamlığı + chart + son run-lar |
| `views/ItemsView.vue` | siyahı: filtr, axtarış (250 ms debounce), səhifələmə, CSV, çap |
| `views/OpportunitiesView.vue` | kataloq: 8 filtr, axtarış, modal, rəsmi tarixlər |
| `views/StarredView.vue` | ulduzlanmışlar (elan + opportunity qarışıq) |
| `views/LoginView.vue` | iki sütunlu giriş ekranı (brend + forma) |
| `lib/filter.ts` | `matchesOpportunity`, `fundingLabel` |
| `lib/dates.ts` | `deadlineInfo`, `daysSince`, `isDeadlineStale` |
| `lib/url.ts` | `safeUrl` (yalnız http/https) |
| `styles/` | 4 modul: main (tokenlər), layout, components, views (+print) |

**Dizayn sistemi:** zümrüd + qızılı, 6 səth, 5 radius, 2 kölgə, gradient hero/kart; `body.light`
tokenləri override edir; `prefers-reduced-motion`, `:focus-visible`.

**PWA:** `frontend/public/manifest.webmanifest` + `icon.svg`; telefon “Ana ekrana əlavə et”.

**Status/oxunmuş/ulduz:** App səviyyəsində `stars/statuses/reads`; server `app.db` ilə sinxron,
`localStorage` fallback.

## 6. Data modeli

### `data/panel.db` (köhnə panel, read-only)

| Cədvəl | Sahələr |
|---|---|
| `items` | `uid PK, kind, title, url, source, source_url, company, location, salary, tags, published, published_ts, first_seen, last_seen, score, is_new` |
| `state` | `uid, field (star/read/status), value, ts` |
| `runs` | `id, started, finished, added, total, errors` |

### `panel-app/data/app.db` (yeni panel state)

| Cədvəl | Sahələr |
|---|---|
| `state` | `uid, field, value, item_json, ts` (PK: uid+field) |
| `state_history` | `id, uid, field, value, item_json, ts` (status dəyişiklikləri) |

### Opportunity kataloqu (`panel-app/data/opportunities/*.json`)

```
id, kind(job|education), title, organization, country, city, category,
levels[], funding_type, language, deadline(ISO|"Varies"), deadline_note,
deadline_url, deadline_checked, description, official_url, source_name,
source_url, last_checked, verified, featured, status(active|archived),
employment_type, visa_sponsorship, salary, tuition, scholarship_type, level_summary
```

Qaydalar: `status=archived` və vaxtı keçmiş `deadline` API-dən çıxarılır; `deadline_checked`
30 gündən köhnədirsə kartda “Yenilənmə lazımdır”; tarix yoxdursa “Rəsmi səhifədə yoxla” linki.

## 7. Təhlükəsizlik

| Mövzu | Tətbiq |
|---|---|
| Parol | PBKDF2-SHA256, 200 000 iterasiya, 16 bayt salt (`auth.json`) və ya `PANEL_APP_PASSWORD` |
| Sessiya | HMAC imzalı stateless token, `panel_session` cookie (HttpOnly, SameSite=Lax, 12 s) |
| Login limiti | 60 s-də 5 cəhd → `429` |
| API qorunması | Parol varsa bütün `/api/*` (auth istisna) → `401` |
| Başlıqlar | `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `COOP`, CSP |
| Body limiti | 1 MB → `413` |
| SQL | Yalnız parametrləşdirilmiş sorğular; köhnə DB `mode=ro` |
| XSS | `esc()` + `safeUrl()` (yalnız http/https) |
| Update | `X-Panel-Action: update` + origin yoxlaması + 30 s interval + lock |
| Tunel | Parol yoxdursa quick tunnel **açılmır** (`exit 2`) |
| Sirlər | `auth.json`, `session_secret`, `telegram.json`, `.env` git-ə düşmür |

## 8. Test və keyfiyyət

| Qat | Alət | Say |
|---|---|---|
| Backend | unittest + pytest | **105** |
| Frontend | Vitest (lib + hash + komponent + composable) | **43** |
| E2E | Playwright (desktop + mobile) | **28** |
| Statik | Ruff, Black, Mypy, ESLint, Prettier, vue-tsc | — |
| Əhatə | coverage.py (backend, minimum **80%**) | **87%** |

```powershell
scripts\check.ps1            # hamısı
scripts\check.ps1 -Quick     # lint + typecheck
cd panel-app\frontend; npm run check
cd panel-app\backend; .\.venv\Scripts\python -m unittest discover -s tests -v
```

- **pre-commit** quraşdırılıb: Ruff/Black (backend), ESLint/Prettier (frontend), YAML/JSON, whitespace.
- CI: `.github/workflows/panel-app-ci.yml` (ruff, black, mypy, coverage ≥80%, ESLint, Prettier,
  typecheck, vitest, build, Playwright E2E).
- **Frontend arxitekturası:** `App.vue` yalnız kompozisiya/qoşulmadır; məntiq composable-lardadır:
  `usePanelState` (ulduz/status/oxunmuş + server/sync), `useMeta` (counts/health/update),
  `useAuth` (giriş/çıxış), `useSync` (Gist), `useAi` (Ollama), `useTheme`/`useDensity`, `lib/tabs.ts`.
- **Backend arxitekturası (service layer):**
  - `app/db/` — `connection.py` (panel.db read-only + app.db state bağlantıları),
    `migrations.py` (versiyalı SQLite migration-ları: state, indekslər, saved_searches).
  - `app/services/` — `items`, `opportunities`, `state`, `analytics`, `saved_searches` servisləri;
    router-lər yalnız HTTP qatıdır, SQL/məntiq servislərdədir.
  - Bütün endpoint-lərdə Pydantic `response_model` sprxemləri (`schemas.py`); `repository.py`
    köhnə importlar üçün deprecated uyğunluq qatıdır.
  - Yeni API-lər: `GET /api/items/{uid}`, `POST /api/state/bulk`, `GET /api/analytics/summary`,
    `GET /api/sources`, `GET/POST/DELETE /api/saved-searches`.
  - Əlavə modullar: `services/reminders.py` (`/api/reminders`), `services/search.py` (`/api/search`),
    `services/applications.py` (`/api/applications/summary`), `services/system.py`
    (`/api/system/info`, `/api/backups`, `/api/backup`), `services/profile.py` (CV profili, 0–100 uyğunluq balı, `/api/recommendations`),
    `services/notes.py` (CRM qeydləri), `services/companies.py` (şirkət kataloqu), `services/settings.py`
    (bildiriş açar sözləri), `services/exports.py` (`.ics` təqvim, CSV/JSON export), migration v4 (profil/qeydlər).
  - UI: şirkət saytı/əlaqə/təsvir kartlarda, “Qeydlər” paneli, CV profili modalı və “Sənə uyğun
    vakansiyalar”, `.ics` təqvim düyməsi; brend işarəsi kompas emblemidir (indigo–bənövşəyi–çəhrayı).
- Test izolyasiyası: backend `PANEL_APP_DB`/`PANEL_APP_AUTH_FILE` temp; E2E ayrı backend (8790) +
  ayrı state DB (`backend/tests/.e2e`), real məlumata toxunmur.

## 9. Lokal AI (Ollama + Continue)

| Element | Dəyər |
|---|---|
| Ollama | 0.40.22, `127.0.0.1:11434`, Windows girişində avtomatik |
| Modellər | `qwen2.5-coder:1.5b` (986 MB, ~4.5 s) · `qwen2.5-coder:3b` (1.9 GB, ~7.7 s) |
| GPU | RTX 3050 4 GB, 100% GPU, 2048 kontekst, VRAM ~2.4–3.3 GB |
| Redaktor | VS Code **Continue** 2.0.0 (`~/.continue/config.yaml`) |
| Skript | `scripts\ai.ps1` |

**Kritik:** 4096 kontekst 4 GB VRAM-i aşır və model donur → `OLLAMA_CONTEXT_LENGTH=2048`
(user env) təyin edilib.

```powershell
scripts\ai.ps1
ollama run qwen2.5-coder:1.5b "Bu funksiyanı izah et"
```

## 10. Uzaq giriş (telefon)

### Tailscale (aktual, sabit ünvan)

```powershell
tailscale serve --bg 8780
# https://desktop-0ibvoqi.tail9c9339.ts.net  (yalnız tailnet)
```

Telefonda Tailscale app (eyni hesab) → ünvanı aç → “Ana ekrana əlavə et”.
Noutbuk açıq/oyaq olmalıdır; yatanda telefon çıxış tapmır.

### Cloudflare quick tunnel (müvəqqəti)

```powershell
panel-app\TUNEL-BASLAT.bat
```

- Parol yoxdursa **açılmır**; URL hər dəfə dəyişir; edge 1–2 dəqiqəyə hazır olur.
- `000/502` görünərsə gözləyin; bağlamaq: Ctrl+C. Arxa planda qalıbsa:
  `Stop-Process -Name cloudflared -Force`.

### GitHub Pages — noutbuk açmadan (statik rejim, 0 ₼)

- `.github/workflows/deploy-pages.yml` — hər 2 saatda (Bakı vaxtı 08:00–22:00) və
  `main`-ə push zamanı: `tools/fetch_all.py` → `panel-app/tools/export_static.py` →
  `VITE_STATIC_API=1 VITE_BASE=./ npm run build` → GitHub Pages.
- Ünvan: `https://<istifadeci>.github.io/<repo>/` (pulsuz HTTPS subdomen, domen almaq lazım deyil).
- Frontend `src/api/static.ts`: `/api/*` sorğularını `api/*.json` fayllarından oxuyur;
  ulduz/oxunmuş/status `localStorage`-da saxlanılır (statik saytda backend yoxdur).
- `panel-app/tools/export_static.py` ictimai snapshot yazır: `star`, `is_read`, `status`,
  `score` çıxarılır; `public_excluded_sources` və `public_exclude_kinds` tətbiq olunur.
- Data `data/panel.db` GitHub-a commit olunmur: Actions `actions/cache` ilə saxlayır,
  `learning.json` isə repoda açıq kataloq kimi izlənir.
- Telefondan idarə: GitHub app/web və ya `github.dev` → faylı redaktə/commit → avtomatik deploy.
- Lokal rejim (`127.0.0.1:8780`) əvvəlki kimidir: `VITE_STATIC_API` verilmədikdə API işləyir.

### Variant müqayisəsi

| Variant | Sabit ünvan | Telefon | Noutbuk lazım | İctimai | Xərc |
|---|---|---|---|---|---|
| GitHub Pages (statik) | ✅ | ✅ | **Xeyr** | ✅ | 0 |
| Tailscale | ✅ | ✅ | Bəli | ❌ | 0 |
| Cloudflare named + domen | ✅ | ✅ | Bəli | ✅ | ~$10/il |
| Quick tunnel | ❌ | ✅ | Bəli | ✅ | 0 |
| VPS | ✅ | ✅ | **Xeyr** | ✅ | ~$5/ay |

## 11. Masaüstü tətbiq (.exe, pywebview + PyInstaller)

- Mənbə: `panel-app\desktop\launcher.py` — lokal FastAPI-ni öz içində işlədir (boş port
  8795-dən başlayaraq), frontend `dist`-i WebView2 pəncərəsində açır.
- Frozen rejim üçün backend kökü `PANEL_ROOT` env ilə verilir (`backend/app/paths.py`);
  `admin.python_executable()` yeniləmə skriptlərini layihə venv-i ilə işlədir.
- Build: `powershell -ExecutionPolicy Bypass -File panel-app\desktop\build.ps1`
  → `panel-app\desktop\dist\SexsiKomekci\SexsiKomekci.exe` (folder ~50 MB, exe ~10 MB).
- Yoxlama: `SexsiKomekci.exe --check` (pəncərəsiz server testi; log:
  `panel-app\data\desktop.log`).
- Masaüstü qısayolu: `Şəxsi Köməkçi 2.0.lnk` → exe. Proqram internet/GitHub olmadan
  işləyir; internet yalnız "Yenilə" düyməsi üçün lazımdır (lokal venv Python tələb olunur).
- Sessiya və localStorage `panel-app\data\webview\` altında saxlanılır.
- Exe-i layihə qovluğundan kənara köçürsən, yanına `data\`, `panel-app\frontend\dist\`
  qovluqları da lazımdır (tam portativlik üçün `PANEL_ROOT` göstərilməlidir).

### Telegram bildirişləri (lokal + bulud)

- `tools\notify_telegram.py` — yeni elanların xülasəsi (`data\live.json` əsasında).
- `tools\notify_deadlines.py` — 7 gün içində bitən xarici təhsil/iş deadline-ləri; eyni deadline
  bir dəfə göndərilir (`data\tg_deadlines.json`). Test: `python tools\notify_deadlines.py --dry-run`.
- Panelin “Yenilə” düyməsi (backend `admin.py`) yeniləmədən sonra hər iki bildirişi işlədir;
  köhnə `tools\update.ps1` planı da davam edir.
- GitHub Actions `deploy-pages.yml` hər cloud yeniləməsindən sonra Telegram bildirişi göndərir:
  repo secret-ləri `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID` lazımdır; dedup faylları cache-dədir.
- Token/chat lokalda `data\telegram.json`-dadır (git-ə düşmür).
- **Açar söz filtri:** `data\notify_config.json` (`{"keywords": [...]}`) və ya env
  `TELEGRAM_KEYWORDS`; buludda GitHub repo variable `TELEGRAM_KEYWORDS`. Filtr aktivdirsə yalnız
  uyğun YENİ elan olanda bildiriş gəlir (4 hərfdən qısa sözlər söz sərhədi ilə yoxlanılır;
  `remote` kateqoriya adına görə də uyğun gəlir).
- **Bot əmrləri** (`tools\telegram_bot.py`, yalnız `chat_id`-ə cavab verir):
  `/latest`, `/search <söz>`, `/deadlines`, `/digest`, `/keywords`, `/help`.
  Buludda `.github/workflows/telegram-bot.yml` hər 10 dəqiqədə `getUpdates` yoxlayır
  (data cache-dən `panel.db`, `live.json` oxunur, offset `data/tg_bot_state.json`-da saxlanılır);
  lokal paneldə “Yenilə” düyməsi də botu bir dəfə işlədir.

### Cihazlar arası sinxronizasiya (GitHub Gist)

- Frontend `src/composables/useSync.ts` + `SyncSettings.vue` (☁ düyməsi / sidebar kartı).
- Ulduz, status və oxunmuşlar Gizli Gist faylında (`panel-state.json`) saxlanılır; hər giriş
  `{ts, ...}` timestamp ilə birləşdirilir (yeni qalib gəlir, silmə tombstone ilə).
- Token yalnız cihazın `localStorage`-ında saxlanılır; GitHub **classic** token, yalnız `gist`
  scope. İlk cihaz Gist ID-ni avtomatik yaradır, digər cihazlara eyni token + Gist ID verilir.
- Backend CSP `connect-src` siyahısına `https://api.github.com` əlavə edilib.
- Avtomatik sinxron: açılışda, yerli dəyişiklikdən 1.5 san sonra, hər 60 san və `online` /
  `visibilitychange` hadisələrində.

### Tam müstəqil masaüstü exe (onefile)

- Build: `powershell -ExecutionPolicy Bypass -File panel-app\desktop\build.ps1`
  → `panel-app\desktop\dist\SexsiKomekci.exe` (~27 MB, tək fayl). Quraşdırılmış nüsxə:
  `Desktop\SexsiKomekci.exe`.
- Exe içində: backend (PyInstaller), frontend `dist`, `tools/*.py` skriptləri,
  ilkin `seed/` (learning, places, config nümunəsi, təmizlənmiş panel.db, opportunities).
- İstifadəçi datası: `%LOCALAPPDATA%\SexsiKomekci\` (`data/panel.db`, `panel-app/data/app.db`,
  `opportunities`, `webview`, `logs`). `PANEL_HOME` env ilə dəyişdirilə bilər.
- Yeniləmə skriptləri xarici Python tələb etmir: exe özü `SexsiKomekci.exe --run-tool fetch_all.py`
  rejimində işlədir (`launcher.py` → `runpy`, admin `_run_tool`, nəticə log faylı ilə).
- `tools` skriptləri `PANEL_HOME`-u nəzərə alır; backend `APP_DATA/DATA_ROOT/DIST/TOOLS`
  env/`PANEL_DIST_DIR`/`PANEL_TOOLS_DIR` ilə yönləndirilir.
- Mövcud layihə datası `%LOCALAPPDATA%\SexsiKomekci`-yə köçürülüb (state/profile/notes/panel.db).

## 12. Yedəkləmə və bərpa

- `panel-app\YEDEK-AL.bat` → `Desktop\YEDEKLER\panel-app-backup-<tarix>.zip`
  (SQLite `backup()` + `opportunities/*.json` + `manifest.json`, ZIP bütövlüyü yoxlanılır).
- Avtomatik: Task Scheduler `PanelApp-Yedek` (gündəlik 21:00).
- Köhnə panel: `4-YEDEK-AL.bat` (source + data, tokenlər çıxarılır).
- Bərpa: ZIP-i aç → `app.db` və `opportunities/` fayllarını `panel-app\data\` altına qaytar.
- Geri qaytarma (kod): `git reset --hard <commit>`.

## 12. Mənbə uyğunluğu (hüquqi qeydlər)

| Mənbə | Status | Qeyd |
|---|---|---|
| AZ nəşriyyat RSS | ✅ | yalnız başlıq + link (+ qısa sitat) |
| Hacker News / texno RSS | ✅ | public API / başlıq + link |
| Şirkət karyera portalları: Kapital Bank (`careers.bir.az` API), Azercell (`careers.digitalecosystem.az`), Xalq Bank, PAŞA Bank, Wolt (`careers.wolt.com`) | ✅ | yalnız rəsmi karyera səhifələri; başlıq + rəsmi link; tam mətn köçürülmür |
| Tap.az iş elanları (`tap.az/elanlar/is-elanlari`) | ✅ | robots.txt-ə uyğun açıq kateqoriya; saat/dəqiqə tarix, JSON-LD JobPosting, açıq əlaqə/sayt; detal sorğuları keşlənir + fasilə ilə; saatda maks. 2 səhifə |
| Xəbər keyfiyyət filtri (`tools/news_filter.py`) | ✅ | yalnız karyera/iqtisadiyyat/texnologiya/təhsil mövzuları; futbol/şou/kriminal/hava atılır; hər mənbədən maks. 10 |
| LinkedIn və şəxsi kontakt bazaları | ❌ | ToS/qeyri-ictimai məlumat səbəbilə scraping edilmir; əlaqə yalnız açıq rəsmi elanlardan götürülür |
| İş elanı saytları (jobsearch.az, RemoteOK, Remotive, Arbeitnow, Jobicy, WeWorkRemotely) | ❌ deaktiv | `tools/company_sources.py`; köhnə elanlar bazadan silinir (`db.purge_sources`) |
| Google News | ❌ deaktiv | yalnız şəxsi, qeyri-kommersiya feed reader |
| ATS API-ları (Greenhouse/Lever/Ashby) | 🔒 gələcək | yazılı icazə/partner müqaviləsi tələb olunur |

- **Köhnəlik siyasəti:** `job_max_age_days=90` (vakansiyalar), `content_max_age_days=180`
  (digər məzmun); tarixsiz elanlarda `first_seen` 180 gündən köhnədirsə silinir (`db.prune_old`).
  Export da eyni qaydaları tətbiq edir; yalnız `COMPANY_SOURCE_NAMES` vakansiyaları ictimai sayta düşür.
- Köhnə “yaşıl” Panel.html frontend-i geridə qaldı: 8765 serveri, Startup VBS və
  `SexsiKomekciPaneli-Yenile` taskı söndürüldü; `admin` yeniləyişi artıq `make_site.py` işlətmir.

- Hər kartda “Rəsmi mənbə ↗”; loqolar yalnız icazə ilə (hazırda istifadə olunmur).
- Xaricdə iş/təhsil kataloqu **rəsmi portal/proqram** səviyyəsindədir, fərdi vakansiya deyil.
- 29 kart: 3 dəqiq ISO tarix (Eiffel, KAUST, EPFL), qalanı `Varies` + rəsmi link; 5 kart yoxlanmamış
  (JS-render / 403 / 503) — `deadline_checked` yoxdur.
- Hüquqi məsələlər **peşəkar hüquqşünas** tərəfindən təsdiqlənməlidir.

## 13. Nə etdik (xronologiya)

1. **Audit** — köhnə HTML panelin tam analizi (texnologiya, problemlər, hüquqi risklər).
2. **Stage 0–1** — backup, git, P0 təhlükəsizlik (ictimai build sanitizasiyası, Google News off,
   attribution, server auth/rate limit), refaktor, 30 test.
3. **Yeni panel (`panel-app`)** — Vue 3 + Vite + TS + FastAPI; 8 xaricdə iş + 19 xaricdə təhsil kartı.
4. **Sprint 1** — server state (`app.db`), `/api/update`, 9 test.
5. **Sprint 2A–2D** — tablar, dashboard, müraciət, oxunmuş, səhifələmə, status tarixçəsi,
   command palette, print, deadline/filtr dərinləşdirməsi.
6. **Sprint 2E–2H** — opportunity health, yedək modulu, test izolyasiyası, ESLint/Prettier,
   Playwright E2E, Ruff/Black, CI, `deadline_report`, KAUST/EPFL/Chevening/CGS-D, staleness.
7. **Sprint 2I–2J** — UI/UX: debounce, sıx rejim, `/` qısayolu, çap başlığı, a11y, 360px test;
   15 rəsmi portal yoxlanıldı, “Study in Europe” düzəlişi (EC portalı), stale 20 → 5.
8. **Sprint 3A–3C** — lokal auth (parol+sessiya), quick tunnel (parol qapısı), bir proses rejimi,
   watchdog + autostart, PWA, Tailscale.
9. **Sprint 4A** — yeni dizayn sistemi (sidebar, tokenlər, dashboard, modal, login, mobil).
10. **Sprint 4B** — qatlı backend (config/schemas/errors/middleware/routers/keş), frontend
    komponentləri + composables + `ApiError` + hash routing, komponent testləri.
11. **Dev mühiti** — VS Code konfiqurasiyası, pre-commit, `check.ps1`, pytest/mypy, ripgrep/gh/uv,
    Ollama + Continue lokal AI (4 GB VRAM üçün 2048 kontekst).

## 14. Məhdudiyyətlər və növbəti addımlar

### Məhdudiyyətlər

1. `App.vue`-də state məntiqi qalır → `usePanelState()`/`useMeta()`/`useAuth()` çıxarıla bilər.
2. Router kitabxanası yoxdur (hash routing əl ilə); SSR yoxdur.
3. Skeleton/loading shimmer yoxdur.
4. `mypy` CI-də məcburi deyil; coverage həddi yoxdur.
5. CSP-də `style-src 'unsafe-inline'` (Vue inline stilləri).
6. CI GitHub-a push edilməyib (remote yoxdur).
7. Domen yoxdur; 24/7 üçün VPS tələb olunur.
8. Lokal AI 1.5B/3B — böyük arxitektura qərarları üçün zəifdir.
9. Opportunity kataloqunda yalnız 3 dəqiq ISO deadline var.

### Növbəti addımlar (prioritet)

1. `usePanelState` + `useMeta` + `useAuth` composable-ları (App-i incəltmək).
2. Skeleton loaders + empty state ikonları.
3. `mypy` + coverage + `vuejs-accessibility` ESLint qaydaları.
4. Opportunity-lərə `last_verified` avtomatik xatırlatma (30 gün).
5. İstəyə bağlı: Cloudflare named tunnel + domen; ya VPS (24/7).
6. İstəyə bağlı: şirkət ATS-ləri üçün yazılı icazə prosesi (300 mənbə hədəfi).

## 15. Troubleshooting

| Problem | Həll |
|---|---|
| Panel açılmır | `panel-app\PANELI-BASLAT.bat`; port: `Get-NetTCPConnection -LocalPort 8780` |
| “Giriş tələb olunur” | Parolu daxil edin; unutmusunuzsa `PAROL-TEYIN.bat --clear` |
| Parol yazılmır (görünmür) | Gizli rejim normaldır → menyuda **2** (görünən) və ya **3** (təsadüfi) |
| Telefon açmır | Tailscale app açıq? `tailscale status`; `tailscale serve --bg 8780` |
| Quick tunnel `000/502` | 1–2 dəqiqə gözlə; `Stop-Process -Name cloudflared -Force` |
| Ollama cavab vermir | `scripts\ai.ps1`; kontekst 2048 olmalıdır |
| Testlər qırmızı | `scripts\check.ps1`; pre-commit hook-ları `pre-commit run --all-files` |
| Backend düşür | Watchdog 60 s-də bərpa edir; log: `panel-app\data\watchdog.log` |

## 16. Sənəd təmizliyi qeydi

Bu fayl yaradılarkən aşağıdakı köhnə sənədlər **silinib** (məzmunu buraya birləşdirildi):

- `docs/STAGE-0-1-REPORT.md`, `docs/PUBLIC-PLATFORM-ARCHITECTURE.md`,
  `docs/P1-SOURCE-RESEARCH.md`, `docs/P1-SOURCE-RESEARCH.csv`, `docs/CLEANUP-REPORT.md`,
  `docs/DEV-SETUP.md`
- `panel-app/docs/ARCHITECTURE.md`, `AUTH.md`, `DESIGN.md`, `TUNNEL.md`, `REMOTE-ACCESS.md`,
  `CODING-STANDARDS.md`, `SPRINT-2E…2J.md`

Saxlanılan yeganə sənədlər: **bu fayl**, `OXU-MENI.md` (köhnə panel), `panel-app/README.md`
(qısa giriş), `SOURCE-COMPLIANCE.md` (mənbə uyğunluğu siyahısı).

> Yeni sənəd yaratmazdan əvvəl bu fayla bölmə əlavə etməyi üstün tutun — tək mənbə qalsın.
