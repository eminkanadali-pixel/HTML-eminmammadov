# Sprint 2G — təsdiqlənmiş deadline məlumatı və "rəsmi səhifə" keçidi

Tarix: 2026-12-13

> Prinsip: **yalnız rəsmi səhifədə yazılmış tarixlər**. Tarix yoxdursa `deadline = "Varies"` qalır,
> kartda **“Rəsmi səhifədə yoxla ↗”** linki göstərilir. Uydurma tarix əlavə edilmir.

## 1. Rəsmi mənbələrdən yoxlanan faktlar

| Proqram | Rəsmi səhifə | Nəticə |
|---|---|---|
| **Eiffel (Campus France)** | campusfrance.org/en/eiffel-scholarship-program-of-excellence | “2027 Campaign … Deadline for the reception of applications by Campus France: **January 6, 2027 included**.” → `deadline: 2027-01-06` |
| **Chevening** | chevening.org/scholarship/azerbaijan | “Applications for **2027-2028** Chevening Scholarships are **now closed**.” Timeline: açılış **avqust 2026**, bağlanış **oktyabr 2026** (dəqiq gün ölkə səhifəsində). → tarix qeydi |
| **Erasmus Mundus** | eacea.ec.europa.eu/scholarships/erasmus-mundus-catalogue_en | “Most master’s programmes require applications … **between October and January** … contact the consortium.” → tarix qeydi (konsorsiuma görə) |
| **MEXT** | mext.go.jp/…/1373897.htm | “selected on the recommendation of **Japanese Embassy/Consulate General, University, or Authority**.” → tarix qeydi (ölkəyə görə) |
| **Vanier** | vanier.gc.ca/en/home-accueil | “**We are no longer accepting applications** for the Vanier … refer to the **Canada Graduate Research Scholarship – Doctoral** program.” → `status: archived` |
| **CGS-D** (yeni) | nserc-crsng.gc.ca/students-etudiants/pg-cs/cgsd-bescd_eng.asp | “Application deadline … Directly to the agency: **October 17**”; 40 000 CAD/il, 36 ay → yeni kart, tarix qeydi |
| **Pearson (U of T)** | future.utoronto.ca/pearson | Məktəb nominasiyası tələb olunur; dəqiq tarix səhifədə → tarix qeydi |
| **Fulbright** | foreign.fulbrightonline.org | Tarixlər ölkə proqramına görə → tarix qeydi |
| **DAAD** | daad.de | Təqaüd verilənlər bazasında proqrama görə → tarix qeydi |

## 2. Data dəyişiklikləri

Yeni sahələr (`data/opportunities/*.json`):

- `deadline_note` — rəsmi səhifədəki izah (Azərbaycanca).
- `deadline_url` — tarixlərin rəsmi ünvanı.
- `deadline_checked` — yoxlama tarixi (`2026-12-13`).

Yenilənən kartlar: `edu-eiffel`, `edu-erasmus-mundus`, `edu-daad`, `edu-mext`, `edu-fulbright`, `edu-pearson`, `edu-vanier`.
Yeni kartlar: `edu-cgsd`, `edu-chevening`.

Nəticə: 29 kart (28 aktiv + 1 arxiv), 20 təhsil + 8 iş.

## 3. UI

- Kartda ISO deadline varsa → rəngli nişan (`N gün qaldı`).
- Tarix yoxdursa → **“Rəsmi səhifədə yoxla ↗”** (dashed chip, `deadline_url` və ya `official_url`).
- Modalda yeni sətirlər: **Tarix qeydi**, **Tarix yoxlanıb**; düymə **“Rəsmi tarixlər ↗”**.

## 4. API yoxlaması

```
/api/opportunity-health        -> total 29, active 28, archived 1, verified 28
/api/opportunities?kind=education -> 20
/api/opportunities?q=eiffel    -> deadline 2027-01-06 + note + url + checked
/api/opportunities?deadline_days=30 -> 1  (Eiffel)
```

## 5. Testlər

| Yoxlama | Nəticə |
|---|---|
| Backend unittest | 24/24 OK |
| Frontend Vitest | 11/11 OK |
| Playwright E2E | 22/22 (desktop + mobile) |
| ESLint / Prettier | OK |
| vue-tsc / vite build | OK |
| Ruff / Black | OK |

## 6. Məhdudiyyətlər

- Yalnız **bir** proqram üçün dəqiq ISO tarix var (Eiffel, 6 yanvar 2027). Digərləri rəsmi səhifədəki qeydlə göstərilir.
- Chevening 2027–28 pəncərəsi bağlanıb; növbəti pəncərə avqust 2027 — rəsmi səhifə belə yazır.
- Vanier arxivə salınıb (rəsmi olaraq bağlanıb); CGS-D əvəzedici kimi əlavə edilib.
- Tarixlər dəyişə bilər: `deadline_checked` və `deadline_url` hər kartda göstərilir.
- Rəsmi tarixlər yalnız 2026-12-13 tarixində yoxlanılıb; dövri yenilənmə tələb olunur.
