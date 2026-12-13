# İctimai Vakansiya Platforması — P0

Bu qovluq **yeni ictimai platformanın** lokal P0 skeletidir. Mövcud
`Sexsi-Komekci` şəxsi paneli ayrı qalır və bu qovluq onun fayllarına,
bazasına, serverinə və Task Scheduler tapşırığına toxunmur.

## P0 əhatəsi

- Django 5 + Django REST Framework
- PostgreSQL 16
- Redis 7 + Celery
- Next.js + TypeScript
- Docker Compose ilə lokal işlək mühit
- Django Admin
- Backend/frontend health-check
- `.env.example`, `.gitignore`, README
- Backend və frontend ilkin testləri
- API ↔ frontend ilkin əlaqəsi

**P0-a daxil deyil:** 300 mənbə, mövcud panel bazasının miqrasiyası,
tam istifadəçi qeydiyyatı/CV, ödəniş, AI, hüquqi icazəsi yoxlanılmamış mənbələr,
domen/hostinq/deploy.

## Struktur

```text
platform/
├─ docker-compose.yml
├─ .env.example
├─ backend/
│  ├─ Dockerfile
│  ├─ requirements.txt
│  ├─ manage.py
│  ├─ config/          # settings, urls, celery, wsgi/asgi
│  └─ core/            # health endpoint, Celery task, testlər
└─ frontend/
   ├─ Dockerfile
   ├─ package.json
   ├─ app/             # Next.js App Router
   ├─ lib/api.ts
   └─ tests/
```

## Tələblər

- Docker Desktop (Linux engine) və Docker Compose
- Boş portlar: `3000`, `8000`, `5432`, `6379`
- PostgreSQL/Redis yalnız `127.0.0.1`-ə bind olunur (internetə açıq deyil)

## İlk qurulum

```powershell
cd C:\Users\Emin\Desktop\Sexsi-Komekci\platform
Copy-Item .env.example .env
# .env faylında SECRET_KEY və parolları dəyişin
docker compose up --build -d
docker compose ps
```

`docker compose` `.env` faylını avtomatik oxuyur. `.env` Git-ə düşmür.

## Ünvanlar

| Xidmət | Ünvan |
|---|---|
| Frontend | http://localhost:3000 |
| Frontend health | http://localhost:3000/api/health |
| Backend health | http://localhost:8000/api/health/ |
| Django Admin | http://localhost:8000/admin/ |

### Admin istifadəçisi

```powershell
docker compose exec backend python manage.py createsuperuser
```

və ya `.env`-dəki `DJANGO_SUPERUSER_EMAIL` / `DJANGO_SUPERUSER_PASSWORD`
ilə:

```powershell
docker compose exec backend python manage.py createsuperuser --noinput
```

## Testlər

```powershell
# Backend (Django TestCase, PostgreSQL test bazası)
docker compose exec backend python manage.py test

# Frontend (Vitest)
docker compose exec frontend npm test
```

Əlavə yoxlamalar:

```powershell
docker compose exec backend python manage.py check
docker compose exec frontend npm run typecheck
```

## Health yoxlamaları

- Backend `/api/health/` — PostgreSQL `SELECT 1` və Redis `PING` yoxlayır.
  Hər ikisi OK-dirsə `200`, əks halda `503` (`status: degraded`).
- Frontend `/api/health` — Next.js route-un özü.
- Docker healthcheck-ləri backend/frontend üçün aktivdir.

## Təhlükəsizlik qeydləri

- `DJANGO_SECRET_KEY`, DB parolu və digər secret-lər yalnız `.env`/environment-dən oxunur.
- `DEBUG` yalnız `.env`-də `DJANGO_DEBUG=true` olduqda aktivdir.
- `CORS_ALLOWED_ORIGINS` və `CSRF_TRUSTED_ORIGINS` açıq şəkildə konfiqurasiya olunur.
- PostgreSQL və Redis portları `127.0.0.1`-ə bind olunub.
- `SESSION_COOKIE_HTTPONLY`, `SameSite=Lax`, `X_FRAME_OPTIONS=DENY`,
  `SECURE_CONTENT_TYPE_NOSNIFF` aktivdir.
- Prodüksiyada `DJANGO_DEBUG=false`, HTTPS, `DJANGO_SECURE_COOKIES=true`,
  real `DJANGO_ALLOWED_HOSTS` və güclü secret-lər tələb olunur.
- `.env`, `node_modules`, `.next`, `__pycache__` Git-ə düşmür.

## Faydalı komandalar

```powershell
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f worker
docker compose exec backend python manage.py shell
docker compose exec db psql -U platform -d platform
docker compose down          # data qalır
docker compose down -v       # DB/Redis volume-ları silinir (DİQQƏT!)
```

## P1 (növbəti mərhələ, təsdiq tələb olunur)

> Mənbə araşdırması: `docs/P1-SOURCE-RESEARCH.md` və `docs/P1-SOURCE-RESEARCH.csv`
> (50 şirkət, ATS/ToS/robots qiymətləndirməsi; heç bir mənbə aktivləşdirilməyib).

1. `companies`, `sources`, `jobs`, `job_sources` modelləri + miqrasiyalar.
2. Django Admin-də şirkət/mənbə/vakansiya idarəetməsi.
3. 30–50 real ATS mənbəyi (hüquqi gate ilə).
4. Dedupe/closed detection qaydaları.
5. `GET /api/v1/jobs` siyahı API-si və Next.js-də vakansiya siyahısı.
6. İlk real data ilə smoke test.

## Məlum məhdudiyyətlər

- P0 yalnız lokal inkişaf üçündür; production konfiqurasiyası və deploy yoxdur.
- Django modelləri hələ yoxdur (P1).
- Frontend sadə health səhifəsidir; dizayn sistemi P2-də genişlənəcək.
- Celery-də yalnız `ping` task-ı var.
- Mövcud şəxsi panelin datası bu platformaya köçürülməyib.
