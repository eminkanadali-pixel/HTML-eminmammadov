# Arxitektura (v0.3)

## 1. Backend qatları

```
app/
├─ main.py          app factory: CORS, middleware, router-lər, static mount
├─ config.py        Settings (env-driven, frozen dataclass)
├─ schemas.py       Pydantic sorğu modelləri (StateUpdate, LoginRequest)
├─ security.py      IP əsaslı login rate limit
├─ errors.py        ApiError + HTTPException/Validation/500 handler-ləri
├─ middleware.py    request-id, log, təhlükəsizlik başlıqları, body limiti
├─ logging_ctx.py   request-id contextvar
├─ routers/
│  ├─ health.py         /api/health, /counts, /stats
│  ├─ items.py          /api/items
│  ├─ opportunities.py  /api/opportunities, /opportunity-health, /deadline-report, /meta
│  ├─ state.py          /api/state, /status-history
│  ├─ auth.py           /api/auth/*
│  └─ admin.py          /api/update (lock + origin + interval)
├─ repository.py    SQLite (read-only) + JSON kataloq + state DB
├─ auth.py          PBKDF2 + HMAC sessiya
└─ backup.py        konsistent yedək
```

### Sorğu axını

```
Client → CORS → RequestContext (rid, log) → BodyLimit → AuthGuard → Router
                                  ↓
                        Error handlers (ApiError/HTTP/422/500)
```

- Hər cavabda `X-Request-ID` (girişdən gəlirsə təkrar istifadə olunur).
- Təhlükəsizlik başlıqları: `nosniff`, `X-Frame-Options: DENY`, `no-referrer`,
  `Permissions-Policy`, `COOP`, CSP (docs/openapi istisna).
- Xəta formatı:
  ```json
  {"detail": "...", "error": {"code": "http_400", "message": "...", "request_id": "..."}}
  ```
- POST gövdəsi `PANEL_MAX_BODY_BYTES` (default 1 MB) ilə məhdudlaşır → `413`.

### Keş

`load_opportunities()` JSON fayllarını **mtime əsaslı** keşləyir; fayl dəyişməyəndə disk oxunmur.
`clear_catalog_cache()` test/əl ilə yeniləmə üçün mövcuddur.

### Konfiqurasiya (env)

| Dəyişən | Default | Təyinat |
|---|---|---|
| `PANEL_ALLOWED_ORIGINS` | localhost:5173/4173/8780 | CORS |
| `PANEL_LOGIN_LIMIT` / `PANEL_LOGIN_WINDOW` | 5 / 60 s | login rate limit |
| `PANEL_UPDATE_MIN_INTERVAL` | 30 s | `/api/update` tezliyi |
| `PANEL_MAX_BODY_BYTES` | 1 000 000 | body limiti |
| `PANEL_LOG_LEVEL` | INFO | log səviyyəsi |

## 2. Frontend qatları

```
src/
├─ App.vue              orkestrasiya (auth, meta, state, tablar)
├─ api/http.ts          mərkəzi fetch: ApiError, timeout, X-Request-ID
├─ api/client.ts        tipli endpoint funksiyaları
├─ composables/
│  ├─ useUi.ts          theme + density (localStorage)
│  └─ useHashRoute.ts   tab ↔ URL hash (#/all) sinxronu
├─ components/
│  ├─ AppSidebar.vue    brend + tab-lar + status
│  ├─ AppTopbar.vue     başlıq, axtarış, əməliyyatlar
│  ├─ CommandPalette.vue Ctrl+K palette (öz klaviatura idarəsi)
│  ├─ ItemCard.vue / OpportunityCard.vue
├─ views/               Dashboard, Items, Opportunities, Starred, Login
└─ lib/                 filter, dates, url
```

- **`ApiError`** — status/kod/request-id; `isAuth`, `isRateLimited` köməkçiləri.
- **Hash routing** — `#/home`, `#/abroad_jobs`; geri/irəli düymələri işləyir, deep link mümkündür.
- **Theme/density** — composable-lar, `body.light` / `body.compact`.
- **Palette** — komponent daxilində ↑↓/Enter/Esc; App yalnız `Ctrl+K` açır.

## 3. Test piramidası

| Qat | Alət | Say |
|---|---|---|
| Backend unit/integration | unittest + pytest | **49** |
| Frontend unit | Vitest | **7** (filter) + **7** (dates) + **3** (hash) + **7** (komponent) = **24** |
| E2E | Playwright (desktop + mobile) | **28** |
| Statik | Ruff, Black, ESLint, Prettier, vue-tsc | — |

## 4. Prinsiplər

1. Router-lər nazikdir; məntiq `repository`/`auth`-dadır.
2. Xarici giriş həmişə Pydantic ilə validasiya olunur.
3. Hər sorğu izlənə biləndir (request-id həm logda, həm cavabda).
4. Frontend API ilə yalnız `api/` qatı vasitəsilə danışır.
5. Komponentlər "ağılsız" (props/emits), məntiq composable-larda.
6. Testlər izolyasiyalıdır: backend temp DB, E2E ayrı backend+DB.
