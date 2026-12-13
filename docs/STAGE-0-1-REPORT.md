# STAGE 0 + STAGE 1 — İCRA HESABATI

Tarix: 2026-12-13
Layihə: `C:\Users\Emin\Desktop\Sexsi-Komekci`
Əhatə: təhlükəsizlik/məxfilik düzəlişləri, hüquqi mənbə nəzarəti, attribution,
kod təkrarının azaldılması, test sistemi. **Yeni ictimai platforma kodlaşdırılmayıb.**

## 1. Backup və geri qaytarma

| Nə | Yer |
|---|---|
| Tam ZIP (token daxil) | `C:\Users\Emin\Desktop\YEDEKLER\Sexsi-Komekci-FULL-20261213-092753.zip` |
| SQLite konsistent nüsxə | `C:\Users\Emin\Desktop\YEDEKLER\panel-20261213-092753.db` |
| Git baseline commit | `1239ad4` (`main`) |
| Tarixli adi yedək | `YEDEKLER\Sexsi-Komekci-Yedek-<tarix>.zip` |

Geri qaytarma: `git reset --hard 1239ad4` və ya FULL ZIP-i açmaq.
Sonrakı dəyişikliklər ayrıca commit-lərlə saxlanılır.

## 2. P0 düzəlişləri

1. **Public məxfilik:** `tools/make_site.py` yaradıldı. `deploy/index.html`
   artıq `star`, `is_read`, `status`, `score`, şəhər və `places` kataloqunu
   göstərmir. `public_excluded_sources` və `public_exclude_kinds` konfiqurasiya
   ilə idarə olunur.
2. **Google News:** `enable_google_news=false`. Pipeline artıq Google News RSS
   çağırmır (şəxsi paneldə də). Köhnə 7 sətir bazada qalır, amma ictimai
   build-də filterlənir.
3. **Remotive limiti:** 6 saat interval (`remotive_min_hours`) və
   `data/source_state.json` ilə izlənir; gündə ≤4 sorğu.
4. **robots.txt:** `jobsearch.az` üçün `robots_allowed()` yoxlaması.
5. **Dürüst User-Agent:** Chrome spoofing əvəzinə `SexsiKomekciPanel/2.1`.
6. **Attribution:** hər kartda kliklənən “Mənbə: X ↗” linki; `source_url`
   sahəsi DB-də və snapshot-da; `safeUrl()` ilə yalnız `http(s)`.
7. **Server təhlükəsizliyi:** LAN rejimində token/cookie auth; POST üçün
   Origin/CSRF yoxlaması; `/api/update` üçün `X-Panel-Action`; rate limit;
   təhlükəsiz header-lər; xəta idarəetməsi.
8. **Token idarəsi:** `TELEGRAM_TOKEN` / `TELEGRAM_CHAT_ID` env dəstəyi;
   `PANEL_TOKEN` env; `data/server_token.txt` (git-ə düşmür).
9. **Backup:** tarixli ZIP + “son yedək”; SQLite `backup()` ilə konsistent;
   `telegram.json` və `server_token.txt` tokenləri çıxarılır; `.git`/`.tools` yedəyə düşmür.
10. **Git:** `.gitignore` ilə `data/`, Panel.html, deploy/index.html, docx,
    tokenlər, `__pycache__` istisna edildi.

## 3. Kod təkrarının azaldılması

- `tools/common.py` yaradıldı: `clean`, `http_get`, `parse_date`, `dedupe`,
  `freshen`, `make_uid`, `now_iso`, `load_config`, `parse_int`, `source_state`,
  `robots_allowed`, `SOURCE_HOME`.
- `sources.py` və `db.py` bu modula keçirildi; təkrar funksiyalar silindi.
- `fetch_live.py` köhnə pipeline-ı arxivdən çıxarıldı; yerinə `fetch_all.py`-yə
  yönləndirən şim qoyuldu.
- `make_dashboard.py`-də ölü `CSS_FILES/JS_FILES` məntiqi silindi;
  `SOURCE_HOME` tək Python mənbəyindən inject olunur.
- `jobsearch` parserinin greedy regex-i düzəldildi (ikinci elanı udurdu).
- `prune()` `published_ts` əvəzinə `last_seen` əsaslıdır; tarixsiz elanlar da təmizlənir.
- `is_new` yalnız həmin çekilişdə iştirak edən `kind`-lər üçün sıfırlanır.

## 4. Testlər

- `python -m unittest discover -s tests -v`
- **30 test, hamısı OK** (common, parserlər, DB, public sanitizer, server security).
- `run-tests.bat` əlavə edildi.

## 5. Functional yoxlamalar

| Yoxlama | Nəticə |
|---|---|
| `fetch_all.py` | 632 elan, 8.9 san, Google News deaktiv |
| `make_dashboard.py` | Panel.html 316 KB, 25 mənbə, JS `node --check` OK |
| `make_site.py` | deploy 218 elan, `Tərtər` yoxdur, şəxsi sahələr 0, xaric mənbə 0 |
| `make_panel_docx.py` | Word sənədi yaradıldı |
| `/api/health`, `/api/counts`, `/api/items` | 200 |
| `/api/state` content-type yoxdur | 415 |
| `/api/state` yanlış Origin | 403 |
| `/api/update` header yoxdur | 403 |
| LAN tokensiz / tokenlə | 401 / 200 |
| `make_backup.py` | 628 KB tarixli ZIP, tokenlər çıxarılıb |

## 6. Məlum məhdudiyyətlər

- `jobsearch.az`, Arbeitnow, Remotive, WWR üçün yazılı hüquqi razılaşma hələ yoxdur;
  ona görə ictimai build-dən çıxarılıblar.
- Google News-un köhnə 7 sətri şəxsi bazada qalır (ictimai build-də yoxdur).
- `places` yalnız şəxsi paneldədir.
- `source_url` köhnə sətirlərin bir hissəsində boşdur; yeni çekilişlər doldurur.
- Mövcud panelin 3 dizayn qatı/duplikat JS funksiyaları hələ tam birləşdirilməyib
  (public platforma ayrıca qurulacaq; panelin işini pozmamaq üçün təxirə salınıb).
- Hüquqi məsələlər peşəkar hüquqşünas təsdiqi tələb edir.

## 7. Növbəti addım

Yeni ictimai platformanın arxitekturası və mərhələli planı:
`docs/PUBLIC-PLATFORM-ARCHITECTURE.md`. Kodlaşdırma üçün təsdiq gözlənilir.
