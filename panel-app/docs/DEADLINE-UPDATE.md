# Tarix məlumatının yenilənməsi (deadline)

> Qayda: **yalnız rəsmi səhifədə yazılmış tarix**. Tarix yoxdursa `deadline = "Varies"` qalır və
> kartda “Rəsmi səhifədə yoxla ↗” linki göstərilir. Təxminlə tarix yazılmır.

## 1. Hansı kartlar yenilənməlidir?

```powershell
cd C:\Users\Emin\Desktop\Sexsi-Komekci\panel-app
backend\.venv\Scripts\python.exe -X utf8 tools\deadline_report.py
```

Hesabat üç qrup göstərir:

- **Yenilənmə lazımdır** — `deadline_checked` 30 gündən köhnədir (və ya ümumiyyətlə yoxdur).
- **Vaxtı keçmiş** — `deadline` keçmişdədir (kart siyahıdan avtomatik çıxarılır).
- **Dəqiq ISO tarix yoxdur** — yalnız qeyd/link var.

Həddi dəyişmək: `--days 60`.

## 2. Necə yeniləmək

1. Kartın `deadline_url` ünvanını aç (rəsmi səhifə).
2. Orada **dəqiq tarix** varsa:
   - `deadline`: `YYYY-MM-DD` (məs. `2027-01-06`).
   - `deadline_note`: qısa izah (Azərbaycanca, rəsmi mətndən).
3. Dəqiq tarix yoxdursa:
   - `deadline`: `"Varies"` saxla.
   - `deadline_note`: rəsmi səhifədəki ifadə (məs. “Tarixlər ölkəyə görə dəyişir”).
4. `deadline_checked`: bu günün tarixi (`YYYY-MM-DD`).
5. Proqram bağlanıbsa: `status: "archived"` (kart siyahıdan çıxar).

## 3. Yoxlama

```powershell
# JSON sintaksisi
backend\.venv\Scripts\python.exe -X utf8 -c "import json,glob;[json.load(open(p,encoding='utf-8')) for p in glob.glob('data/opportunities/*.json')];print('JSON OK')"

# Testlər
cd backend
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests
cd ..\frontend
npm test
npx playwright test
```

Sonra `git add` + commit. Tarix dəyişikliyi **mütləq** `deadline_url` ilə birlikdə saxlanılır ki,
istifadəçi mənbəni yoxlaya bilsin.

## 4. Hansı hallarda avtomatik gizlədilir?

- `status = "archived"`.
- `deadline` ISO tarixdir və keçmişdədir.
- Kart 30 gündən çoxdur yoxlanmayıbsa **gizlədilmir**, sadəcə “Yenilənmə lazımdır” nişanı alır.

## Mövcud vəziyyət (2026-12-13, Sprint 2J)

| Kart | deadline | Qeyd |
|---|---|---|
| `edu-eiffel` | 2027-01-06 | Campus France rəsmi səhifəsi |
| `edu-kaust` | 2027-01-03 | 2027 payız qəbulu |
| `edu-epfl` | 2026-12-15 | 2027 fellowship, IS-Academia |
| `edu-chevening` | Varies | 2027–28 bağlanıb; növbəti: avqust 2027 |
| `edu-cgsd` | Varies | Hər il 17 oktyabr |
| `edu-turkiye-burslari` | Varies | Rəsmi “Application Calendar” |
| `edu-erasmus-mundus`, `edu-mext`, `edu-fulbright`, `edu-daad`, `edu-pearson` | Varies | Qeyd + rəsmi link |
| `edu-campus-france`, `edu-nl`, `edu-se`, `edu-japan`, `edu-jasso`, `edu-finland`, `edu-norway`, `edu-erasmus-plus`, `edu-study-europe` | Varies | Rəsmi portal qeydi (2026-12-13 yoxlanılıb) |
| `job-eures`, `job-usajobs`, `job-canada`, `job-jet`, `job-sweden`, `job-finland` | — | Rəsmi portal qeydi (2026-12-13 yoxlanılıb) |
| **Yoxlanmamış** (`edu-educationusa`, `edu-canada`, `edu-cci`, `job-germany`, `job-uk`) | Varies | JS-render / 403 / Radware / 503 — `deadline_checked` yoxdur |

`deadline_checked` olmayan kartlar admin hesabatında “yenilənmə lazımdır” kimi görünür; kartlarda isə
yalnız “Rəsmi səhifədə yoxla” linki göstərilir.

