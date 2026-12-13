# Sprint 2F — axtarış, deadline nişanı və avtomatik yedək

Tarix: 2026-12-13

## 1. Opportunity axtarışı və filtrlər

- **Yerli axtarış** (`OpportunitiesView`): `localQ` + qlobal `q` birləşir (`effectiveQ`).
- Filtrlər: **Yalnız təsdiqli** (`verified`) və **7 gündə bitən** (`deadline_days=7`).
- **Sıfırla** düyməsi bütün filtrləri və axtarışı təmizləyir.
- Sayğac: `{{ filtered.length }} / {{ all.length }} nəticə`.

## 2. Deadline nişanı

- `src/lib/dates.ts` → `deadlineInfo(deadline, now)`:
  - `none` — boş və ya `Varies` (nişan yoxdur),
  - `invalid` — ISO deyil (mətn olduğu kimi göstərilir),
  - `expired` — keçmiş tarix,
  - `today` — `Son gün`,
  - `soon` — `Sabah bitir` / `N gün qaldı` (≤7),
  - `later` — `N gün qaldı` (≤30) və ya ISO tarix.
- Kart: `data-deadline` atributu + rəngli chip.
- Modal: `2026-06-15 (5 gün qaldı)` formatı.
- **Uydurma tarix yaradılmır**: məlumat yoxdursa nişan göstərilmir.

## 3. Backend

- `filter_opportunities(..., verified=False, deadline_days=0)`.
- `GET /api/opportunities` yeni parametrlər:
  - `verified=true` — yalnız `verified: true` sətirlər.
  - `deadline_days=7` — yalnız 0–7 gün içində bitənlər (ISO tarixi olanlar).
- Vaxtı keçmiş və `archived` sətirlər hər halda çıxarılır.

## 4. Avtomatik yedək

- `panel-app/tools/setup-backup-task.ps1` → Task Scheduler tapşırığı **PanelApp-Yedek**.
  - Gündə 21:00, `-StartWhenAvailable`, batareyada da işləyir, 15 dəq limit.
  - `python -X utf8 -m app.backup` (`backend` işçi qovluğu).
- Manual test: `schtasks /Run /TN "PanelApp-Yedek"` → yeni ZIP yarandı (`panel-app-backup-20261213-132125.zip`).
- Silmək: `Unregister-ScheduledTask -TaskName "PanelApp-Yedek" -Confirm:$false`.
- Köhnə panelin `SexsiKomekciPaneli-Yenile` tapşırığına toxunulmadı.

## 5. Test nəticələri

| Yoxlama | Nəticə |
|---|---|
| Backend unittest | 20/20 OK |
| Frontend Vitest | 11/11 OK (2 fayl) |
| Playwright E2E | 20/20 (desktop + mobile) |
| ESLint / Prettier | OK |
| vue-tsc / vite build | OK |
| Ruff / Black | OK |
| Real `app.db` | toxunulmayıb |

API yoxlaması (canlı backend):

```
kind=job            -> total=8
kind=job&verified=1 -> total=8
kind=job&deadline_days=7 -> total=0   (real deadline məlumatı hələ yoxdur)
kind=job&q=eures    -> total=1
kind=job&q=zzz      -> total=0
```

## 6. Məhdudiyyətlər

- Opportunity kataloqunda real `deadline` dəyərləri yoxdur (`Varies`/boş) → “7 gündə bitən” filtri hazırda 0 nəticə verir. Bu, dürüst vəziyyətdir; uydurma tarix əlavə edilməyib.
- Deadline məlumatı yalnız rəsmi mənbədən təsdiqlənəndə əlavə olunmalıdır.
- Yedək lokal `Desktop\YEDEKLER` qovluğuna yazılır; bulud nüsxəsi yoxdur.
- `setup-backup-task.ps1` hazırda cari istifadəçi üçün tapşırıq yaradır (admin tələb etmir).
