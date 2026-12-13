# Sprint 2H — tarix təzəliyi, yenilənmə qaydası və 3 yeni proqram

Tarix: 2026-12-13

## 1. Yeni təsdiqlənmiş proqramlar

| Kart | deadline | Rəsmi sübut |
|---|---|---|
| `edu-kaust` | **2027-01-03** | kaust.edu.sa/en/study/applying-to-kaust → “APPLICATIONS FOR FALL 2027 ADMISSION: 3 JANUARY 2027”; “All admitted students receive … KAUST Fellowship” |
| `edu-epfl` | **2026-12-15** | epfl.ch/…/master-excellence-fellowships → “New deadline for the 2027 EPFL Master Excellence Fellowship … December 15 … January 31 for EPFL students” |
| `edu-turkiye-burslari` | `Varies` | turkiyeburslari.gov.tr → tarix dərc olunmayıb; rəsmi “Application Calendar” bölməsinə keçid |

Cəmi: **32 kart** (31 aktiv + 1 arxiv), 24 təhsil + 8 iş.

## 2. Tarix təzəliyi (staleness)

- `deadline_checked` 30 gündən köhnədirsə kartda **“Yenilənmə lazımdır”** nişanı (amber).
- Tarix ümumiyyətlə yoxdursa kartda nişan göstərilmir (kart “Rəsmi səhifədə yoxla” linki ilə işləyir),
  lakin **admin hesabatında** “yenilənmə lazımdır” kimi görünür.
- Modalda `Tarix yoxlanıb` sətrində “· yenilənmə lazımdır” qeydi.
- Dashboard-da **“N yenilənmə lazım”** göstəricisi.

## 3. Hesabat API və CLI

```powershell
# API
GET /api/deadline-report?max_age_days=30
# -> {total, max_age_days, stale[], expired[], missing_iso[]}

# CLI
cd panel-app
backend\.venv\Scripts\python.exe -X utf8 tools\deadline_report.py --days 30
```

Hesabat nəticəsi (2026-12-13):

```
total=31  stale=20  expired=0  missing_iso=28
health: total=32 active=31 archived=1 expiring_soon=1 verified=31 stale=20
deadline_days=7 -> 1 (edu-epfl)
```

`stale=20` — `deadline_checked` sahəsi olmayan köhnə kartlardır; onlar üçün rəsmi səhifə
yoxlanması tələb olunur (uydurma tarix yazılmır).

## 4. Yenilənmə qaydası

Tam təlimat: **`docs/DEADLINE-UPDATE.md`**

1. `tools/deadline_report.py` ilə hansı kartların köhnəldiyini gör.
2. `deadline_url` ünvanını aç, rəsmi tarixi yoxla.
3. Dəqiq tarix varsa `YYYY-MM-DD`, yoxdursa `Varies` + `deadline_note`.
4. `deadline_checked` = bu gün.
5. Testlər + commit.

## 5. Testlər

| Yoxlama | Nəticə |
|---|---|
| Backend unittest | 28/28 OK |
| Frontend Vitest | 14/14 OK |
| Playwright E2E | 22/22 |
| ESLint / Prettier | OK |
| vue-tsc / vite build | OK |
| Ruff / Black | OK |

## 6. Məhdudiyyətlər

- 28 kartda dəqiq ISO tarix yoxdur (rəsmi səhifələrdə tarix dərc olunmur və ya proqrama görə dəyişir).
- `edu-epfl` tarixi (15 dekabr) yaxınlaşdığı üçün 2026-12-15-dən sonra kart avtomatik gizlədiləcək;
  növbəti dövr üçün yenidən yoxlanmalıdır.
- `deadline_checked` köhnəlməsi avtomatik yenilənmir; `deadline_report.py` yalnız hesabat verir.
- Yedək lokal qovluğa yazılır; bulud nüsxəsi yoxdur.
