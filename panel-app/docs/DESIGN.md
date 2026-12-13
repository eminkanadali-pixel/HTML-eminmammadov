# Dizayn sistemi (v2 — "emerald editorial")

Tarix: 2026-12-13

## 1. Prinsiplər

1. **Bir mərkəz** — sidebar naviqasiya, sağda geniş iş sahəsi (desktop); mobilde üfüqi tab-lar.
2. **Şüşə + dərinlik** — sticky topbar (blur), gradient hero, yumşaq kölgələr.
3. **İki accent** — zümrüd (əsas) + qızılı (vurğu: ulduz, eyebrow, təhsil).
4. **Az səs-küy** — kartlarda 2px accent xətti yalnız hover-də; animasiyalar 120–200 ms.
5. **Əlçatanlıq** — `:focus-visible`, `prefers-reduced-motion`, ARIA rolları.

## 2. Tokenlər (`styles/main.css`)

| Qrup | Tokenlər |
|---|---|
| Səth | `--bg`, `--bg-soft`, `--surface`, `--surface-2`, `--surface-3`, `--glass` |
| Mətn | `--ink`, `--ink-soft`, `--mut` |
| Xətlər | `--line`, `--line-strong` |
| Aksent | `--accent`, `--accent-2`, `--accent-ink`, `--accent-soft`, `--gold`, `--warn`, `--danger` |
| Radius | `--r-xs` 10, `--r-sm` 12, `--r-md` 16, `--r-lg` 20, `--r-xl` 26 |
| Kölgə | `--shadow-1`, `--shadow-2` |
| Qradient | `--grad-hero`, `--grad-accent`, `--grad-card` |

İşıqlı rejim `body.light` sinfində **eyni tokenləri** override edir → komponentlər dəyişmir.

## 3. Fayl strukturu

| Fayl | Məzmun |
|---|---|
| `styles/main.css` | tokenlər, reset, tipoqrafiya, utility, compact, reduced-motion |
| `styles/layout.css` | app shell, sidebar, brand, tab-lar, topbar, search, banner, footer, responsive |
| `styles/components.css` | düymələr, panel, kart, chip, ulduz/status, state, history, palette, modal, login |
| `styles/views.css` | dashboard (hero, stat, chart, runs), section head, filtrlər, print |

`main.ts` onları sıra ilə import edir (kaskad qaydası qorunur).

## 4. Əsas komponentlər

- **Sidebar**: `.sidebar` + `.tabs` + `.tab` (aktiv: gradient fon + sol accent xətti + count pill).
- **Topbar**: başlıq + tarix, axtarış (ikonlu pill), status, yenilə/tema/sıx/çıxış.
- **Hero**: `.hero` (gradient + grid overlay), CTA-lar, meta çiplər, şüşə `.health` kartı.
- **Stat kartları**: 4 sütun, hover lift, radial glow, tabular rəqəmlər.
- **Kartlar**: `.card` (hover lift + üst accent xətti), `.card-top` (kind/country/date), `.chips`, `.actions`.
- **Modal**: blur backdrop, 26px radius, uppercase `dt`, sticky görünüşlü header, action düymələri.
- **Login**: iki sütun (brend paneli + forma), mobilde yalnız forma.

## 5. Mobil

- ≤900px: sidebar → yuxarı blok; tab-lar üfüqi scroll (snap + sağ kənar fade).
- Topbar: başlıq → axtarış (tam en) → düymələr; ≤560px refresh ikon-only.
- 360×740 və Pixel 7 üçün Playwright testləri (üfüqi overflow yoxdur).

## 6. Yoxlama

```powershell
cd panel-app\frontend
npm run lint && npm run typecheck && npm test && npm run build
npx playwright test
```

Nəticə: ESLint 0, Vitest 14/14, E2E 28/28, build ~31 KB CSS (gzip ~7 KB).

## 7. Skrinşotlar

Lokal olaraq `%TEMP%\panel-shots\` qovluğunda saxlanılır (repoya düşmür):
`01-dashboard-dark`, `02-education-dark`, `03-modal-dark`, `04-education-light`,
`05-dashboard-light`, `06-mobile-dashboard`, `07-mobile-jobs`, `08-education-final`, `09-mobile-final`.

## 8. Gələcək ideyalar

- Meilisearch ilə anlıq axtarış (indiki 250 ms debounce + client filter kifayətdir).
- Skeleton yükləmə (kartlar üçün shimmer).
- Şəkil/loqo dəstəyi (yalnız icazəli mənbələr).
- PWA service worker (oflayn oxuma) — hazırda yalnız manifest.
