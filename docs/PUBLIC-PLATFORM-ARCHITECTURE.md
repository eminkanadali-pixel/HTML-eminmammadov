# İCTİMAİ VAKANSİYA PLATFORMASI — ARXİTEKTURA VƏ İNKİŞAF PLANI

> Bu sənəd **plamdır**; yeni platformanın kodu hələ yazılmayıb.
> Mövcud `Sexsi-Komekci` paneli şəxsi idarəetmə/monitorinq aləti kimi qalır.

## 1. İki məhsul modeli (C variantı)

> **Arxiv qeydi (2026-12-13):** `platform/` P0 layihəsi arxivlənib və işçi qovluqdan
> çıxarılıb. Əsas məqsəd HTML panelidir; bu sənəd gələcək üçün plan kimi saxlanılır.

| Məhsul | Məqsəd | Texnologiya | Yerləşmə |
|---|---|---|---|
| **Şəxsi panel** (mövcud) | Şəxsi monitorinq, yedək, Telegram, Word | Python stdlib + SQLite + tək HTML | `Sexsi-Komekci/` (dəyişmir) |
| **İctimai platforma** (P0 arxiv) | Vakansiya axtarışı, şirkətlər, hesablar, CV | Django + Postgres + Redis + Next.js | `platform/` (arxiv; backupda) |

Panelin parserləri və mənbə təcrübəsi yeni platformanın ingestion qatına köçürülür.
Panel public sayt deyil; `deploy/index.html` yalnız sanitizə olunmuş demo snapshot-dır.

## 2. Repo strukturu (təklif)

```
Sexsi-Komekci/
├─ tools/                      # mövcud panel (qalır)
├─ data/                       # panelin şəxsi datası (git-ə düşmür)
├─ docs/
│  ├─ STAGE-0-1-REPORT.md
│  └─ PUBLIC-PLATFORM-ARCHITECTURE.md
└─ platform/                   # P0 arxiv (backupda; işçi qovluqda yoxdur)
   ├─ backend/                 # Django 5 + DRF
   ├─ workers/                 # Celery task-ları / adapterlər
   ├─ frontend/                # Next.js 15 + TypeScript
   ├─ infra/                   # Docker Compose, Nginx, .env.example
   ├─ tests/
   └─ README.md
```

## 3. Texnologiya qərarları

| Qat | Seçim | Niyə |
|---|---|---|
| Backend | **Django 5 + DRF** | Admin, auth, permissions, ORM, i18n, sitemap hazır; solo developer üçün sürətli |
| Baza | **PostgreSQL 16** | Multi-user, JSONB, FTS, `pg_trgm`, `pgvector` |
| Cache/Queue | **Redis 7 + Celery** | Rate limit, sessiya, fon çəkilişi, retry, beat |
| Frontend | **Next.js 15 + TS + Tailwind + shadcn/ui** | SSR/ISR, SEO, per-vakansiya URL, komponentlər |
| Axtarış | Əvvəl Postgres FTS; sonra **Meilisearch** | Diakritik, relevans, sürət |
| Fayl | **Cloudflare R2 / B2 (S3)** | Loqo, CV, eksport; signed URL |
| Deploy | **Docker Compose + Nginx + VPS + Cloudflare** | Reproduksiya, TLS, CDN, WAF |
| Monitorinq | **Sentry + structured logs + uptime** | Xətanı mənbə səviyyəsində gör |
| CI | **GitHub Actions** | Test, lint, build, migrate, deploy |

Alternativ: Django + HTMX (daha az mürəkkəblik, yaxşı SEO) — əgər vaxt məhduddursa.
Next.js seçimi hesablar, şirkət kabineti və premium UX üçün götürülür.

## 4. Data modeli (əsas)

```text
companies(id, slug, name, logo_url, logo_permission, website, careers_url,
          country, city, industry, size, verified, status, timestamps)
sources(id, company_id, type, name, url, auth_ref, rate_limit,
        robots_allowed, tos_reviewed_at, license, attribution_text, enabled,
        last_run_at, last_success_at, last_error, etag, last_modified)
jobs(id, company_id, slug, title, description_html, description_text,
     category_id, employment_type, seniority, city, country, remote,
     salary_min, salary_max, currency, published_at, expires_at,
     first_seen_at, last_seen_at, status, apply_url, canonical_url,
     content_hash, search_vector)
job_sources(job_id, source_id, external_id, source_url, last_seen_at)
users, saved_jobs, applications, cvs, alerts, audit_log
```

- `job_sources` bir vakansiyanın bir neçə mənbədə görünməsini idarə edir.
- `status`: `active` / `stale` / `closed` / `archived`.
- `content_hash` + kanonik URL + fuzzy (trigram) dedupe.

## 5. Ingestion arxitekturası

```text
ATS APIs / lisenziyalı API-lar / RSS / karyera səhifələri
        ↓  (source adapter + hüquqi gate)
Celery worker: rate limit, ETag, retry/backoff, robots, normalization
        ↓
dedupe → closed detection → enrichment → PostgreSQL (+ Redis cache)
        ↓
Django API → Next.js SSR/ISR → istifadəçi
```

- **Adapterlər:** Greenhouse, Lever, Ashby, SmartRecruiters, Workable,
  Recruitee, Teamtailor; RemoteOK/Jobicy/Remotive/Arbeitnow (şərtlərə uyğun);
  AZ nəşriyyat RSS.
- **Hüquqi gate:** `sources.enabled=false` default; `tos_reviewed_at` olmadan
  adapter işə düşmür.
- **Rate limit:** domen başına token bucket; `Retry-After`; `Crawl-delay`.
- **Dedupe:** kanonik URL + `external_id` + `content_hash` + fuzzy.
- **Closed detection:** feed-dən 2 dövr yoxa çıxma, 404/410, `valid_until`,
  `last_seen` köhnəlməsi, əl ilə bağlama.
- **Freshness:** ATS saatlıq; board-lar ToS-a uyğun; AZ səhifələr gündəlik.

## 6. API (v1)

```text
GET  /api/v1/jobs?q=&company=&city=&country=&remote=&category=
     &type=&seniority=&salary_min=&posted_within=&sort=&page=&page_size=
GET  /api/v1/jobs/{slug}
GET  /api/v1/companies/{slug}
GET  /api/v1/companies/{slug}/jobs
GET  /api/v1/filters
POST /api/v1/auth/register | login
GET  /api/v1/me/saved-jobs
POST /api/v1/me/saved-jobs/{job_id}
GET  /api/v1/me/applications
POST /api/v1/me/applications
POST /api/v1/me/cvs
GET  /api/v1/admin/sources
POST /api/v1/admin/sources/{id}/sync
```

## 7. Frontend və SEO

- `/` ana səhifə; `/vakansiyalar` filtrli siyahı; `/vakansiyalar/{slug}` detal.
- `/sirketler`, `/sirketler/{slug}`, `/kateqoriyalar/{slug}`, `/seherler/{slug}`.
- `/hesab` — qeydiyyat, saxlanılanlar, müraciətlər, CV, bildirişlər.
- `JobPosting` JSON-LD, `sitemap.xml`, canonical, OG/Twitter Card, ISR 5–15 dəq.
- Dark/light, mobil-first, ARIA, `prefers-reduced-motion`.

## 8. Təhlükəsizlik və uyğunluq

- Auth: Django session/JWT, Argon2id, e-poçt təsdiqi, Google OAuth.
- CSRF/CORS, rate limit, WAF, CSP, HSTS.
- CV: private S3, signed URL, antivirus, saxlama müddəti.
- Fərdi məlumat: açıq razılıq, silinmə hüququ, GDPR/AZ qanunu.
- Audit log: admin/mənbə/takedown əməliyyatları.
- Backup: gündəlik `pg_dump` + R2, 30 gün rotasiya, restore testi.

## 9. Mərhələli plan (Stage 0/1-dən sonra)

| Mərhələ | Əhatə | Müddət | Nəticə | Təsdiq |
|---|---|---|---|---|
| **P0** | `platform/` skeleti (arxivlənib), Docker, Postgres, Django, admin | 1–2 həftə | İşləyən API skeleti | Bəli (infra) |
| **P1** | Data modeli, miqrasiya, 30–50 ATS mənbəyi | 2–3 həftə | Real vakansiya bazası | Bəli (mənbələr) |
| **P2** | Next.js public MVP: ana, siyahı, filtr, detal, şirkət | 3–4 həftə | SEO-friendly sayt | Bəli (domen/hostinq) |
| **P3** | Hesablar, saxlanılan, müraciət, CV, e-poçt | 2–3 həftə | Şəxsi kabinet | Bəli (e-poçt) |
| **P4** | 300 mənbə, dedupe, closed detection, analitika | 2–3 həftə | Miqyas | Bəli (hüquqi) |
| **P5** | AI uyğunluq (pgvector), şirkət kabineti, moderasiya | 3–4 həftə | Differensiasiya | Bəli (AI xərci) |

**MVP:** P0–P2 ≈ 6–9 həftə. **Tam platforma:** ≈ 4–6 ay (1 developer).

## 10. 300 şirkət hədəfi

- 150–200 qlobal ATS şirkəti + 50–100 AZ şirkəti + 5–10 lisenziyalı API
  = **300+ mənbə**. Bu, texniki olaraq mümkündür.
- 300 AZ şirkətini qısa müddətdə avtomatlaşdırmaq realist deyil; mərhələli genişlənmə.
- Loqolar yalnız icazə ilə; əks halda baş hərf avatarı.
- Hər yeni mənbə moderasiya və hüquqi yoxlamadan keçir.

## 11. Açıq qərarlar (təsdiq tələb olunur)

1. Domen və hostinq (məs. `.az` və ya `.com`, VPS provayderi).
2. Tech stack: Django+Next.js yoxsa Django+HTMX.
3. İlk 30–50 şirkətin siyahısı və onlardan icazə prosesi.
4. Lizenzli API büdcəsi (Adzuna/Jooble/Careerjet/Reed və s.).
5. Hüquqşünas seçimi və ToS auditi.

