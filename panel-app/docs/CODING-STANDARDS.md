# Kod keyfiyyəti və “səhvsiz” inkişaf qaydaları

> “Səhvsiz kod” mümkün deyil; məqsəd səhvləri **erkən** tutmaqdır.

## 1. Tip təhlükəsizliyi

- Frontend: TypeScript `strict: true`.
- Backend: Pydantic modelləri (gələcəkdə).
- API cavabları üçün `types.ts` / OpenAPI.
- `any` yalnız son çarə.

## 2. Lint / format

- Frontend: ESLint + Prettier.
- Backend: Ruff + Black.
- CSS: 4 modul (`main`, `layout`, `components`, `views`); yeni stil əlavə edərkən uyğun fayla yaz,
  tokenlərdən (`var(--surface)`, `var(--accent)`...) istifadə et, hard-coded rəngdən çəkin.
- `pre-commit` / `lint-staged` ilə commit-dən əvvəl yoxlama.

## 3. Testlər

- Backend: `python -m unittest discover -s tests -v` (hazırda 40 test).
- Frontend: `npm test` (Vitest, hazırda 14 test).
- E2E: `npx playwright test` (desktop + mobile, hazırda 28 test).
- Gələcəkdə:
  - API contract testləri
  - Playwright E2E
  - Property-based testlər (parser/dedupe üçün)
  - Mutation testing (Stryker)

## 4. CI

GitHub Actions:
1. backend test
2. frontend test
3. typecheck
4. build
5. lint (əlavə olunanda)
6. security scan

Qırmızı CI = merge yoxdur.

## 5. API müqaviləsi

- Backend cavabları sabit saxlanmalıdır.
- Frontend `api/client.ts` tipləri ilə uyğun olmalıdır.
- Dəyişiklikdə əvvəl test, sonra kod.

## 6. Data keyfiyyəti

- Köhnə DB yalnız read-only (`mode=ro`).
- Yeni opportunity məlumatlarında `official_url`, `source_url`, `last_checked`, `verified`.
- Ulduz/oxunmuş/status serverdə (`panel-app/data/app.db`) saxlanılır; localStorage fallback-dır.
- Backend unittest-ləri `PANEL_APP_DB` env dəyişəni ilə müvəqqəti state DB işlədir — real data dəyişməməlidir.
- E2E testləri `backend/tests/.e2e/app.db` istifadə edən ayrıca backend (8790) və frontend (5174) üzərində işləyir; real state DB-yə yazmır.
- Duplicate: `id` unikal olmalıdır.

## 7. Təhlükəsizlik

- `safeUrl()` yalnız `http(s)` linklərinə icazə verir.
- Xarici linklər `rel="noopener noreferrer"`.
- Secret-lər `.env`-də; repoya düşmür.
- Domen/hostinq yoxdur; local only.

## 8. Kiçik addımlar

- Bir dəfəyə bir funksiya.
- Kiçik commit-lər.
- Dəyişiklikdən sonra test.
- Geri qaytarmaq üçün Git.
