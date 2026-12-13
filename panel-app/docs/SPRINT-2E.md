# Sprint 2E — sağlamlıq, yedək və test izolyasiyası

Tarix: 2026-12-13

## Əlavə olunanlar

1. **`GET /api/opportunity-health`**
   - `total`, `active`, `archived`, `expired`, `expiring_soon` (7 gün), `verified`, `last_checked`.
   - Dashboard-da “Mənbə sağlamlığı” paneli.

2. **Avtomatik filtrləmə**
   - `status = archived` olan opportunity-lər siyahıdan çıxarılır.
   - `deadline < bugün` olanlar da çıxarılır.

3. **Yedək modulu** (`backend/app/backup.py`)
   - SQLite `backup()` ilə konsistent `app.db` nüsxəsi.
   - `opportunities/*.json` faylları.
   - `manifest.json` (tarix, fayl siyahısı).
   - ZIP bütövlüyü `testzip()` ilə yoxlanılır.
   - `panel-app\YEDEK-AL.bat` ilə işə salınır.
   - Test: `tests/test_backup.py` — roundtrip + integrity.

4. **Test izolyasiyası**
   - `repository.state_db()` — `PANEL_APP_DB` env dəyişəni ilə override.
   - `tests/test_api.py` müvəqqəti state DB istifadə edir; real `app.db` dəyişmir.
   - `tests/e2e_server.py` — E2E üçün ayrıca backend, `tests/.e2e/app.db`, hər run-da sıfırlanır.
   - `playwright.config.ts` — `webServer` ilə backend (8790) + frontend (5174) avtomatik qalxır.
   - `E2E_BASE_URL` verilərsə, webServer işə düşmür (mövcud serverlərə qarşı test).

5. **CI sadələşdirildi**
   - Manual `nohup` server start-ları silindi; Playwright `webServer` istifadə edir.
   - `python tests/seed_ci.py` yalnız CI üçün `data/panel.db` yaradır.

## Yoxlama nəticələri

| Yoxlama | Nəticə |
|---|---|
| Backend unittest | 14/14 OK |
| Frontend Vitest | 5/5 OK |
| Playwright E2E | 18/18 (desktop + mobile) |
| ESLint / Prettier | OK |
| vue-tsc / vite build | OK |
| Ruff / Black | OK |
| Real `app.db` testlərdən sonra | 0 sətir (dəyişməyib) |
| Yedək ZIP bütövlüyü | OK |

## Məhdudiyyətlər

- `last_checked` yalnız kataloq məlumatıdır; mənbələrin canlı yoxlanması hələ avtomatlaşdırılmayıb.
- Avtomatik arxivləşdirmə yoxdur — yalnız `deadline`/`status` əsaslı filtrləmə.
- Yedək lokal `YEDEKLER` qovluğuna yazılır; bulud nüsxəsi yoxdur.
- CI workflow hələ GitHub-a push edilmədiyi üçün real run olmayıb.
