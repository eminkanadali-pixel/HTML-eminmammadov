# MƏNBƏ UYĞUNLUĞU VƏ ATTRIBUTION (SOURCE COMPLIANCE)

> Bu sənəd texniki/hüquqi araşdırmadır, **hüquqi məsləhət deyil**.
> Scraping, verilənlər bazası hüququ, müəllif hüququ və fərdi məlumat
> məsələləri Azərbaycan Respublikasının qanunları və (AB istifadəçiləri üçün)
> GDPR çərçivəsində **peşəkar hüquqşünas tərəfindən təsdiqlənməlidir**.

## 1. Prinsiplər

1. İcazəsiz kütləvi scraping və yayım **yoxdur**.
2. Hər mənbə üçün texniki + hüquqi yoxlama ayrıca aparılır.
3. Mənbə linki həmişə **kliklənən** və görünən olur.
4. Loqo/trademark yalnız yazılı icazə ilə istifadə olunur.
5. Tam mətn yalnız lisenziya/icazə olduqda saxlanılır; əks halda başlıq + link.
6. `sources` səviyyəsində hüquqi keçid olmadan mənbə işə düşmür.
7. Silinmə/takedown tələbi 24–72 saat ərzində icra olunur.

## 2. Hazırkı mənbələr (Stage 0/1 vəziyyəti)

| Mənbə | Növ | Şərtlər | Şəxsi panel | İctimai build | Qeyd |
|---|---|---|---|---|---|
| Kapital Bank (`careers.bir.az` API) | Rəsmi karyera API | Başlıq + rəsmi link; WAF yox | ✅ | ✅ | Şirkətin öz karyera portalı |
| Azercell (`careers.digitalecosystem.az`) | Rəsmi SuccessFactors səhifəsi | Başlıq + rəsmi link | ✅ | ✅ | Şirkətin öz karyera portalı |
| Xalq Bank (`xalqbank.az`) | Rəsmi karyera səhifəsi | Başlıq + rəsmi link | ✅ | ✅ | Brendli Glorri linkləri |
| PAŞA Bank (`careers.pashabank.az`) | Rəsmi karyera səhifəsi | Başlıq + rəsmi link | ✅ | ✅ | Brendli Glorri linkləri |
| Wolt (`careers.wolt.com`) | Rəsmi karyera səhifəsi | Yalnız Azərbaycan lokasiyaları | ✅ | ✅ | Şirkətin öz saytı |
| Tap.az iş elanları | Açıq elan kateqoriyası (robots.txt icazə verir) | Başlıq + link + açıq JSON-LD/sahə məlumatı; telefon maskası açılmır; sorğu limiti + keş | ✅ | ✅ | Yalnız açıq elan məlumatı, şəxsi kontakt bazaları yox |
| LinkedIn / oxşar şəbəkələr | ❌ istifadə olunmur | ToS scraping-i qadağan edir; əlaqə yalnız rəsmi sayt/elan mətnindən | — | — | Şirkət saytı/rəsmi elan mətni istifadə olunur |
| Job board-lar (jobsearch.az, RemoteOK, Remotive, Arbeitnow, Jobicy, WeWorkRemotely) | ❌ deaktiv | Siyasət: yalnız şirkətlərin öz karyera səhifələri | — | — | Köhnə elanlar `db.purge_sources` ilə silinir |
| Google News RSS | RSS | **Yalnız şəxsi, qeyri-kommersiya feed reader** | ❌ (deaktiv) | ❌ | `enable_google_news` default `false` |
| AZ nəşriyyat RSS | RSS | Başlıq + link; hər saytın şərtləri fərqli | ✅ | ✅ | Tam mətn saxlanmır |
| Hacker News (Algolia) | JSON API | Public API | ✅ | ✅ | Texno xəbərləri |
| Beynəlxalq texno RSS | RSS | Başlıq + link | ✅ | ✅ | TechCrunch, Verge və s. |

## 3. İctimai build-dən çıxarılanlar

`data/config.json`:

```json
{
  "enable_google_news": false,
  "remotive_min_hours": 6,
  "public_exclude_kinds": ["places"],
  "public_excluded_sources": [
    "Google News", "Arbeitnow", "Remotive", "WeWorkRemotely", "jobsearch.az"
  ]
}
```

- `places` şəxsi məkan kataloqudur → ictimai saytda göstərilmir.
- Google News bütün pipeline-da deaktivdir (şəxsi paneldə də).
- Job board-lar tamamilə deaktivdir: `tools/company_sources.py` yalnız şirkətlərin
  rəsmi karyera səhifələrindən vakansiya götürür; köhnə board elanları silinir.
- Köhnəlik: vakansiyalar 90 gün, digər məzmun 180 gündən köhnədirsə silinir (`db.prune_old`).
- İctimai statik snapshot `panel-app/tools/export_static.py` ilə yaradılır; şəxsi `star`,
  `is_read`, `status`, `score` çıxarılır, yalnız `COMPANY_SOURCE_NAMES` vakansiyaları qalır.
- Köhnə `tools/make_site.py` / `Panel.html` (yaşıl legacy frontend) artıq aktiv deyil.

## 4. Attribution necə işləyir

- Hər elanın `source_url` sahəsi var (`common.SOURCE_HOME` xəritəsindən və ya parserdən).
- Frontend `sourceLink()` funksiyası hər kartda/ siyahıda kliklənən
  “Mənbə: X ↗” linki yaradır (`target="_blank" rel="noopener noreferrer"`).
- `SOURCE_HOME` xəritəsi tək mənbədən (`tools/common.py`) gəlir və
  `make_dashboard.py` tərəfindən şablona inject olunur.
- Linklər `safeUrl()` ilə yalnız `http(s)` sxeminə məhdudlaşdırılır (XSS riski azalır).

## 5. Rate limit və texniki qaydalar

| Mənbə | Qayda | Kod |
|---|---|---|
| Remotive | ≥6 saat interval (gündə ≤4) | `common.is_due` + `source_state.json` |
| jobsearch.az | `robots.txt` yoxlaması | `common.robots_allowed` |
| Bütün HTTP | Dürüst User-Agent (`SexsiKomekciPanel/2.1`) | `common.UA` |
| Hamısı | Paralel 10 worker, timeout 25 san | `sources.fetch_all_sources` |

## 6. Gələcək üçün tələblər

- 300+ şirkət üçün **ATS adapterləri** (Greenhouse, Lever, Ashby,
  SmartRecruiters, Workable, Recruitee, Teamtailor) və hər şirkətdən icazə.
- Lizenzli API-lar (Adzuna, Jooble, Careerjet, Reed, USAJOBS, The Muse,
  Bundesagentur) — açar/müqavilə ilə.
- LinkedIn/Indeed scraping **qadağandır**.
- Şirkət loqoları yalnız yazılı icazə ilə; əks halda baş hərf avatarı.
- CV/e-poçt/müraciət məlumatları üçün açıq razılıq, saxlama müddəti,
  silinmə hüququ və şifrələmə.
- Hər yeni mənbə üçün `tos_reviewed_at`, `license`, `attribution_text`,
  `robots_allowed`, `enabled` sahələri olan reyestr.

## 7. Takedown prosesi

1. Mənbə/şirkət yazılı müraciət edir.
2. `sources`/`jobs` sətri `status=disabled` edilir.
3. 24–72 saat ərzində ictimai build-dən çıxarılır.
4. `audit_log`-a səbəb və tarix yazılır.
5. Tələb olunarsa, məlumat tam silinir və backup-lardan da təmizlənir.
