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
.\.venv\Scripts\python -m unittest discover -s tests -v

cd ..\frontend
npm test
npm run typecheck
npm run build
```

## API

- `GET /api/health`
- `GET /api/counts`
- `GET /api/items?kind=jobs_az&q=&limit=200`
- `GET /api/opportunities?kind=job|education&country=&level=&funding=&q=`
- `GET /api/state` / `POST /api/state` (ulduz/oxunmuş/status; item JSON ilə)
- `POST /api/update` (`X-Panel-Action: update`; fetch_all + make_dashboard + make_site)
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
