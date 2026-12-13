# Şəxsi Köməkçi 2.0 — Panel App

Bu qovluq mövcud `Panel.html`-in **paralel** modern versiyasıdır.
Köhnə panel (`Sexsi-Komekci\Panel.html` və `server.py`) toxunulmadan qalır.

## Stack

- Backend: **FastAPI** + SQLite (mövcud `data/panel.db` read-only; `panel-app/data/app.db` state)
- Frontend: **Vue 3 + Vite + TypeScript**
- State: server SQLite (`app.db`) + localStorage fallback
- Yeni bölmələr: `data/opportunities/*.json` (rəsmi mənbələr)

## İşə salma

```powershell
# 1) Backend (port 8780)
cd C:\Users\Emin\Desktop\Sexsi-Komekci\panel-app\backend
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8780

# 2) Frontend (port 5173)
cd C:\Users\Emin\Desktop\Sexsi-Komekci\panel-app\frontend
npm install
npm run dev
```

Açın: `http://localhost:5173`

## Testlər

```powershell
cd panel-app\backend
.\.venv\Scripts\python -m unittest discover -s tests -v   # 12 test

cd ..\frontend
npm test                                                   # 5 test
npm run typecheck
npm run build
npx playwright test                                        # 16 E2E (desktop + mobile)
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

## API

- `GET /api/health`
- `GET /api/counts`
- `GET /api/items?kind=jobs_az&q=&limit=200&hours=&new=&status=&offset=`
- `GET /api/opportunities?kind=job|education&country=&level=&funding=&language=&employment=&visa=&category=&q=`
- `GET /api/state` / `POST /api/state` (ulduz/oxunmuş/status; item JSON ilə)
- `GET /api/status-history`
- `POST /api/update` (`X-Panel-Action: update`; fetch_all + make_dashboard + make_site)
- `GET /api/stats` (stats + runs)
- `GET /api/meta`
- `GET /docs` — FastAPI Swagger

## Yeni bölmələr

- **Xaricdə iş** — EURES, USAJOBS, Canada Job Bank, Make it in Germany, JET, UK Find a job, Sweden, Finland.
- **Xaricdə təhsil** — EducationUSA, Study in Canada, Erasmus Mundus, DAAD, Campus France, Study in NL/SE/JP/FI/NO, MEXT, JASSO, Fulbright, Vanier, Pearson, Eiffel, Erasmus+, CCI.

Bütün kartlarda **rəsmi mənbə** linki var. Fərdi vakansiya məlumatı hələ əlavə edilmir; yalnız rəsmi portal/proqram kataloqudur.

## Vacib

- Köhnə panelin DB-si yalnız **oxunur** (`mode=ro`).
- Ulduzlar `localStorage`-da saxlanılır.
- Domen/hostinq/deploy yoxdur.
- `platform/` (ictimai Django layihəsi) P0 kimi arxivlənib; əsas məqsəd HTML panelidir.
