# Sprint 2J — mənbə məlumatının tamamlanması

Tarix: 2026-12-13

## 1. Nəticə

| Göstərici | Əvvəl | İndi |
|---|---:|---:|
| `deadline_checked` olan aktiv kart | 11 | **26** |
| Yenilənmə lazım (stale) | 20 | **5** |
| Kataloq (aktiv/arxiv) | 31/1 | 31/1 |

## 2. Yoxlanılan və yenilənən kartlar (15)

| Kart | Yoxlanan rəsmi səhifə | Qeyd |
|---|---|---|
| `edu-study-europe` | education.ec.europa.eu/study-in-europe | **Düzəliş:** əvvəlki `studyineurope.eu` rəsmi AB portalı deyil (CREA Ideas Studio SL, kommersiya kataloqu). İndi **European Commission** rəsmi portalı. |
| `edu-campus-france` | campusfrance.org/en | Prosedur proqram/ali məktəbə görə |
| `edu-nl` | studyinnl.org | “Your official starting point” |
| `edu-se` | studyinsweden.se | Swedish Institute rəsmi resursu |
| `edu-japan` | studyinjapan.go.jp/en | JASSO rəsmi portalı |
| `edu-jasso` | jasso.go.jp/en | Təqaüd proqramları |
| `edu-finland` | studyinfinland.fi | Finnish National Agency for Education |
| `edu-norway` | studyinnorway.no | “No individual scholarships open to all international students” |
| `edu-erasmus-plus` | erasmus-plus.ec.europa.eu/opportunities | Rəsmi imkanlar portalı |
| `job-eures` | eures.europa.eu | 2.93M vakansiya, tarixlər elan üzrə |
| `job-usajobs` | usajobs.gov | Hər elanın öz açılış/bağlanış tarixi |
| `job-canada` | jobbank.gc.ca/home | Rəsmi Kanada portalı |
| `job-jet` | jetprogramme.org/en | **Sayt texniki xidmətdədir**; səfirlik səhifəsinə yönləndirir |
| `job-sweden` | arbetsformedlingen.se | Platsbanken |
| `job-finland` | tyomarkkinatori.fi/en | KEHA Centre |

## 3. Yoxlanıla bilməyən kartlar (5)

| Kart | Səbəb | Nə edildi |
|---|---|---|
| `edu-educationusa` | Səhifə JS ilə render olunur; serverdə məzmun yoxdur (831 bayt) | `deadline_checked` **əlavə edilmədi** |
| `edu-canada` | Eyni — JS tətbiqi (5.5 KB HTML) | Əlavə edilmədi |
| `edu-cci` | exchanges.state.gov → **HTTP 403** (bot qoruması) | Əlavə edilmədi |
| `job-germany` | make-it-in-germany.com → **Radware bot yoxlaması** | Əlavə edilmədi |
| `job-uk` | findajob.dwp.gov.uk → **HTTP 503** | Əlavə edilmədi |

Bu kartlar kart UI-da “Rəsmi səhifədə yoxla” linki ilə işləyir; admin hesabatında stale kimi görünür.

## 4. Testlər

| Yoxlama | Nəticə |
|---|---|
| Backend unittest | **32/32 OK** |
| Frontend Vitest | 14/14 OK |
| ESLint / Prettier | OK |
| vue-tsc / vite build | OK |
| Ruff / Black | OK |

Yeni testlər:
- `test_study_in_europe_uses_official_ec_portal`
- `test_portal_cards_have_check_dates_and_notes`
- `test_jet_notes_maintenance_with_embassy_fallback`
- `test_stale_cards_reduced_to_known_unverified` (stale ≤ 6)

## 5. API nəticəsi

```
/api/opportunity-health -> total 32, active 31, archived 1, stale 5
/api/deadline-report    -> stale: edu-educationusa, edu-canada, edu-cci, job-germany, job-uk
```

## 6. Növbəti addımlar (tövsiyə)

1. JS-render olunan səhifələr üçün brauzer əsaslı yoxlama (Playwright ilə oxumaq) — yalnız tarix
   məlumatını **insan** təsdiqlədikdən sonra yazmaq.
2. `job-germany` / `job-uk` üçün alternativ rəsmi səhifə (məsələn, ayrıca “Jobsuche” və “Find a job”
   alt səhifələri) tapıb yoxlamaq.
3. `docs/DEADLINE-UPDATE.md` cədvəlini hər sprintdə yeniləmək.
