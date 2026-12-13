# Sprint 2I — UI/UX cilası (B variantı)

Tarix: 2026-12-13

## 1. Sürətli axtarış (debounce)

- `ItemsView` əvvəl hər klaviatura vuruşunda API sorğusu göndərirdi.
- İndi **250 ms debounce** var; `kind`/`hours`/`onlyNew` dəyişikliyi dərhal yüklənir.
- `onUnmounted` zamanı timer təmizlənir (yaddaş sızması yoxdur).

## 2. Sıx / geniş rejim (density)

- Topbar-da **▥/▤** düyməsi (`aria-pressed`, `aria-label`).
- `body.compact` sinfi: kart padding 16→11 px, gap 8→6 px, başlıq 15→14 px,
  təsvir 2 sətirə kəsilir, chip boşluğu azalır.
- Seçim `localStorage["panel2_density"]`-də saxlanılır, yenidən açılışda bərpa olunur.

## 3. Klaviatura və əlçatanlıq

- **`/`** — axtarış sahəsinə fokus (input/textarea/select içində işləmir).
- `Ctrl/Cmd+K` — command palette (əvvəlki kimi).
- `nav role="tablist"`, tab-larda `role="tab"` + `aria-selected`.
- Xəta banneri `role="alert"`, yeniləmə mesajı `aria-live="polite"`.
- `:focus-visible` üçün aydın kontur; `prefers-reduced-motion` dəstəyi.

## 4. Çap hesabatı

- `.print-head` — yalnız çapda görünən başlıq: bölmə adı, tarix, axtarış mətni.
- Çapda təsvir mətninin 2 sətir kəsilməsi ləğv olunur (`display: block`, clamp sıfır).
- Mövcud qaydalar qalır: topbar/tab/filtr/düymələr gizli, kartlar `break-inside: avoid`.

## 5. Mobil

- Yeni E2E: **360×740** viewport-da üfüqi sürüşmə olmaması (Xaricdə təhsil bölməsi).
- Mövcud Pixel 7 mobil testləri qalır.

## 6. Testlər

| Yoxlama | Nəticə |
|---|---|
| Backend unittest | 28/28 OK |
| Frontend Vitest | 14/14 OK |
| Playwright E2E | **28/28** (14 ssenari × desktop/mobile) |
| ESLint / Prettier | OK |
| vue-tsc / vite build | OK (102.80 KB JS, 12.71 KB CSS) |

Yeni E2E ssenariləri:

1. `compact density persists and slash focuses search`
2. `print header is hidden on screen`
3. `360px viewport has no horizontal overflow`

## 7. Dəyişdirilmiş fayllar

- `frontend/src/App.vue` — density, `/` shortcut, print-head, ARIA
- `frontend/src/views/ItemsView.vue` — debounce
- `frontend/src/styles/main.css` — compact, focus-visible, reduced-motion, print
- `frontend/e2e/app.spec.ts` — 3 yeni ssenari + stabil `brand` selektoru

## 8. Məhdudiyyətlər

- Sıx rejim yalnız görünüşü dəyişir; məlumat yükü azalmır (pagination olduğu kimi qalır).
- Çap hesabatında filtr siyahısı göstərilmir (yalnız axtarış mətni); filtr detalları lazım olsa,
  `.print-head` genişləndirilə bilər.
- Real iPhone/Android cihazda yoxlama hələ aparılmayıb (emulyasiya + 360px testi var).
- Domen/hostinq/auth/deploy hələ yoxdur.
