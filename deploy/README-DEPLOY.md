# 🌐 Saytı pulsuz yayımlamaq (deploy)

Bu qovluqdaki `index.html` — panelin sayt versiyasıdır (oflayn snapshot rejimində işləyir).

---

## Variant 1 — Cloudflare Pages (tövsiyə olunur, 0 ₼)

1. https://dash.cloudflare.com → **Workers & Pages** → **Create** → **Pages** → **Upload assets**
2. Qovluğu (bu `deploy` qovluğunu) **sürüşdürüb atın** (drag & drop)
3. **Deploy** basın → 30 saniyə
4. Ünvan alacaqsınız: `https://panel-xyz.pages.dev`
5. İstəsəniz adı dəyişin: **Settings → Rename** → `komekci.pages.dev`

**Üstünlükləri:** limitsiz bant, pulsuz SSL, sürətli CDN, aylıq 500 build (avtomatik yeniləmə üçün).

## Variant 2 — Netlify Drop (ən sürətli)

1. https://app.netlify.com/drop
2. `deploy` qovluğunu sürüşdürün
3. Hazır: `https://random-name.netlify.app` (adı dəyişmək olar)

## Variant 3 — GitHub Pages (avtomatik yeniləmə ilə)

1. GitHub-da repo yaradın → `index.html` faylını yükləyin
2. **Settings → Pages** → Branch: `main`, folder: `/root` → Save
3. Ünvan: `https://istifadeci.github.io/repo`
4. Avtomatik yeniləmə üçün `.github/workflows/update.yml` əlavə edin
   (nümunə: `update-sample.yml` faylı)

---

## 🔄 Yeniləmə necə olur

Statik saytda server yoxdur, ona görə:

1. Kompüterdə `2-YENILE.bat` işlədin (yeni data gəlir).
2. `4-SAYT-HAZIRLA.bat` işlədin → `tools\make_site.py` `deploy\index.html`-i
   **təmiz ictimai versiya** kimi yaradır (şəxsi state, şəhər və `places` yoxdur).
3. Cloudflare/Netlify-da **yeni versiyanı yenidən yükləyin** (drag & drop).

> Avtomatik istəyirsinizsə: GitHub Actions (Variant 3) hər gün özü rebuild edir.
> `make_site.py` həm də `update.ps1` və serverin “🔄 Yenilə” axınına daxildir.

---

## 🔒 Təhlükəsizlik

- Sayt **ictimaidir** — şəxsi məlumat (büdcə, statuslar, qeydlər) orada YOXDUR.
- `make_site.py` embedded JSON-dan `star`, `is_read`, `status`, `score`, şəhər
  və `places` kataloqunu çıxarır; `public_excluded_sources` mənbələrini filterləyir.
- Bot tokeni (`data\telegram.json`) saytda YOXDUR — təhlükəsizdir.
- İctimai build-dən çıxarılan mənbələr: Google News, Arbeitnow, Remotive,
  WeWorkRemotely, jobsearch.az (hüquqi şərtlərə görə). Ətraflı:
  `../SOURCE-COMPLIANCE.md`.

---

## ⚠️ Domen: pulsuz nədir, mənfi tərəfləri nədir?

| Variant | Nümunə | Qiymət | Kimə uyğun |
|---|---|---|---|
| Hostinq subdomeni | `panel.pages.dev` | 0 ₼ | Şəxsi istifadə, prototip |
| Pulsuz DNS subdomeni | `emin.duckdns.org` | 0 ₼ | Ev serveri (PC açıq olmalı) |
| Pulsuz TLD | `.tk .ml .ga .cf .gq` | 0 ₼ (Freenom bağlanıb) | **Tövsiyə etmirəm** |
| `eu.org` | `panel.eu.org` | 0 ₼ | Uzun təsdiq (həftələr) |
| `.com` | `komekci.com` | ~$10–15/il | Peşəkar görünüş |
| `.az` | `komekci.az` | ~20–40 ₼/il | Yerli brend |

**Pulsuz subdomenin mənfi tərəfləri:**
- Brend etibarı aşağı (`.pages.dev` peşəkar görünmür)
- Ünvan **sizə məxsus deyil** — hostinq siyasətini dəyişsə, itir
- Başqa hosta keçəndə URL dəyişir → bookmark/SEO itkisi
- E-poçt qurmaq olmur (SPF/DKIM yoxdur)
- Bəzi provayderlər pulsuz subdomenləri şübhəli sayır
- SEO: domen autoriteti yığılmır

**Nəticə:** şəxsi alət üçün pulsuz subdomen **tam uyğundur**. Peşəkar/kommersiya üçünsə 15-20 ₼/il domen almağa dəyər — keçid 10 dəqiqəlik DNS işidir, kod dəyişmir.