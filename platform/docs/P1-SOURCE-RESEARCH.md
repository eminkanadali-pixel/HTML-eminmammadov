# P1 — 30–50 VAKANSİYA MƏNBƏSİ ARAŞDIRMASI

Tarix: 2026-12-13 · Əhatə: **50 şirkət** (25 Azərbaycan, 25 beynəlxalq).

> **Metodologiya:** yalnız rəsmi saytlar, karyera səhifələri, ATS sənədləri, ToS səhifələri və robots.txt yoxlanıldı. Heç bir vakansiya scraper-i yazılmadı, ATS adapteri yaradılmadı, real vakansiya məlumatı bazaya əlavə edilmədi, şirkətlərə müraciət göndərilmədi. Bəzi saytlar botları blokladığı üçün (403/429) həmin mənbələr 'yoxlanmadı/bloklandı' kimi qeyd olunub.

## 1. Yekun göstəricilər

| Göstərici | Nəticə |
|---|---|
| Araşdırılan şirkət | **50** (25 AZ + 25 beynəlxalq) |
| Rəsmi karyera URL-i aşkarlandı | **39** (14 AZ + 25 beynəlxalq) |
| Karyera URL-i əlçatan (HTTP 200) | **35** (11 AZ + 24 beynəlxalq) |
| Bloklanmış (403/429) | **4** (Bakcell 429, ABB 403, AZAL 403, Revolut 403) |
| Karyera səhifəsi tapılmadı | **10** (AZ) |
| Üçüncü tərəf karyera platforması | **1** (Kapital Bank → Bir.az) |
| ATS müəyyən edildi | **23** (2 AZ + 21 beynəlxalq) |
| API/RSS mövcuddur | **23** (hamısı ATS API; RSS yoxdur) |
| Qrup A | **0** |
| Qrup B | **23** |
| Qrup C | **27** |

**Qrup tərifləri:** **A** — hüquqi və texniki cəhətdən tam yoxlanmış, yazılı icazə/partner müqaviləsi ilə təsdiqlənmiş (hazırda 0). **B** — texniki mümkündür, lakin yazılı icazə/partner müqaviləsi gözləyir. **C** — API/RSS yoxdur, bloklanıb, robots riski var və ya mənbə uyğun deyil.

> **Nəticə:** Açıq API-nin olması kommersiya istifadəsinə icazə deyil. Bütün ATS provayderləri müştəri/partner müqaviləsi tələb edir; buna görə heç bir mənbə A qrupuna keçirilməyib.

## 2. ATS sistemlərinin araşdırılması

| ATS | Rəsmi sənəd | Autentifikasiya | Açıq vakansiya | Rate limit | Kommersiya / ToS | İnteqrasiya çətinliyi | Qərar |
|---|---|---|---|---|---|---|---|
| Greenhouse | https://developers.greenhouse.io/job-board.html | Public GET üçün auth yoxdur; application POST üçün Basic Auth | Bəli, board public | Rəsmi sənəddə konkret rəqəm yoxdur; 'rate limited' qeyd olunur | Legal hub: https://www.greenhouse.com/legal — kommersiya aqreqasiyası üçün açıq lisenziya yoxdur | Asan | B — yazılı icazə |
| Lever | https://github.com/lever/postings-api | Public GET üçün auth yoxdur | Bəli, postings API | Rəsmi sənəddə konkret rəqəm yoxdur | ToS: https://www.lever.co/legal/terms-of-service — müştəri daxili istifadə; yenidən yayım üçün yazılı icazə yoxdur | Asan | B — yazılı icazə |
| Ashby | https://developers.ashbyhq.com/docs/public-job-posting-api | Public GET üçün auth yoxdur | Bəli, job postings API | Rəsmi sənəddə konkret rəqəm yoxdur | Partner feed: https://developers.ashbyhq.com/docs/dedicated-partner-job-feeds — partner formu + şirkət opt-in | Asan | B — partner müqaviləsi |
| SmartRecruiters | https://developers.smartrecruiters.com/docs/job-posting-api | API Key / Partner API Key / OAuth 2.0 | Job Board API mövcuddur; auth tələb edir | Rəsmi 'Rate Limiting' səhifəsi var | SAP API Policy + partner terms: https://www.smartrecruiters.com/legal/ | Orta | B — partner/auth |
| Workable | https://workable.readme.io/reference/jobs | Public widget endpoint; tam API üçün token | Bəli, public jobs/widget | Rəsmi 'Rate limiting' səhifəsi var | Legal: https://www.workable.com/legal — customer/API terms | Orta | B — yazılı icazə |
| Recruitee | https://recruitee.com/api-webhooks-integrations | API token / public offers endpoint | Public offers endpoint mövcuddur (yoxlanmalı) | Rəsmi sənəddə konkret rəqəm tapılmadı | Terms: https://recruitee.com/terms — müştəri müqaviləsi | Orta | B — müqavilə |
| Teamtailor | https://docs.teamtailor.com/ | API token | Public jobs endpoint mövcuddur (yoxlanmalı) | Rəsmi sənəddə konkret rəqəm tapılmadı | Terms: https://www.teamtailor.com/en/terms-and-conditions/ — müştəri müqaviləsi | Orta | B — müqavilə |
| iCIMS | https://www.icims.com/legal/terms-of-use/ | Partner/subscription auth | Public job-board API yoxdur | Müqavilə ilə | Subscription agreement; partner tələb olunur | Çətin | B/C — partner |
| SuccessFactors | https://help.sap.com/docs/successfactors | OAuth 2.0 / customer/partner credentials | Public job-board API yoxdur | SAP müqaviləsi ilə | SAP SuccessFactors customer/partner terms | Çətin | B — partner |
| Workday | https://www.workday.com/ | Müştəri tenant auth | Rəsmi public job-board API yoxdur | Müqavilə ilə | Workday müştəri müqaviləsi | Çətin | C — tövsiyə edilmir |

**Əsas hüquqi nəticə:** Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Teamtailor, iCIMS və SuccessFactors üçün public API/board olsa da, kommersiya aqreqasiyası üçün şirkətin yazılı icazəsi və/və ya ATS partner müqaviləsi tələb olunur. Workday üçün rəsmi public job-board API yoxdur.

## 3. Azərbaycan bazarı (25 şirkət)

| # | Şirkət | Ölkə | Sayt | Karyera | ATS | API/RSS | Açıq data | ToS | Robots | Kommersiya | Qrup | Uyğunluq / qeyd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Azercell | AZ | https://www.azercell.com/ | https://www.azercell.com/az/career; https://careers.digitalecosystem.az/Azercell/ | SuccessFactors (AZCON shared portal) | SAP SuccessFactors Recruiting API — OAuth/customer/partner; public job-board API yoxdur | Bəli; portalda login olmadan 10 vakansiya görünür | SAP SuccessFactors customer/partner terms; kommersiya aqreqasiyası üçün açıq icazə yoxdur | careers.digitalecosystem.az 200; job listing pages allowed; apply/talentcommunity/services disallowed | Yoxdur — yazılı icazə/partner tələb olunur | **B** | B — texniki mümkün; SuccessFactors auth/partner — AZCON portalı Azercell, Aztelekom, AzInTelecom, Akart, Azeronline, Teleradio brendlərini əhatə edir; HTML scraping tövsiyə olunmur. |
| 2 | Bakcell | AZ | https://www.bakcell.com/ | https://www.bakcell.com/vacancies | Yoxdur (aşkarlanmadı) | Yoxdur | HTML vacancies; bot sorğusu 429 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; Disallow /az; /vacancies sitemap-də var | Yoxdur / yoxlanmayıb | **C** | C — API/RSS yox; rate limit/robots riski — Sitemap-də /vacancies var, lakin bot 429; HTML scraping hüquqi yoxlama tələb edir. |
| 3 | Nar (Azerfon) | AZ | https://nar.az/ | Tapılmadı (404/403) | Yoxdur | Yoxdur | Tapılmadı | Yoxlanmayıb | 200; Disallow /search/ | Yoxdur | **C** | C — rəsmi karyera səhifəsi tapılmadı — Karyera linki sitemap-də yoxdur; 403/404. |
| 4 | AzerTelecom | AZ | https://azertelecom.az/ | https://www.azertelecom.az/career | Yoxdur (aşkarlanmadı) | Yoxdur | HTML karyera səhifəsi 200 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; Disallow /az | Yoxdur | **C** | C — API/RSS yox — AzerTelecom Aztelekom deyil; AZCON portalı ilə qarışdırılmamalıdır. |
| 5 | Azerconnect | AZ | https://azerconnect.az/ | https://www.azerconnect.az/careers; https://www.azerconnect.az/vacancies | Yoxdur (aşkarlanmadı) | Yoxdur | HTML karyera/vakansiya səhifələri 200 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; Disallow /az | Yoxdur | **C** | C — API/RSS yox — Vakansiya səhifəsi var, amma ATS/API aşkarlanmadı. |
| 6 | PASHA Bank | AZ | https://www.pashabank.az/ | https://www.pashabank.az/az/hr-karyera-career; https://www.pashabank.az/az/vakansiyalar | Yoxdur (aşkarlanmadı) | Yoxdur | HTML karyera/vakansiya səhifələri 200 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; Disallow / (bütün sayt) | Yoxdur | **C** | C — robots disallow /; API yox — Karyera səhifəsi işləyir, lakin robots bütün saytı bağlayır. |
| 7 | Kapital Bank | AZ | https://www.kapitalbank.az/ | https://careers.bir.az/ (üçüncü tərəf) | Yoxdur — Bir.az job platforması | Yoxdur | Bir.az-da elanlar görünür | Bir.az şərtləri yoxlanmayıb; Kapital ilə əlaqə təsdiqlənməyib | 200; əsas sayt robots yoxlanıldı | Yoxdur / yoxlanmayıb | **C** | C — üçüncü tərəf, əlaqə qeyri-müəyyən — careers.bir.az Kapital-ın rəsmi portalıdırmı? Yazılı təsdiq yoxdur. |
| 8 | ABB | AZ | https://www.abb-bank.az/ | https://www.abb-bank.az/az/karyera (403) | Yoxdur (bloklanıb) | Yoxdur | Bot üçün 403 | Yoxlanmayıb | 200; Disallow / | Yoxdur | **C** | C — 403 + robots disallow / — Rəsmi karyera səhifəsi botlara bağlıdır. |
| 9 | Bank Respublika | AZ | https://www.bankrespublika.az/ | https://www.bankrespublika.az/az/career | Yoxdur (aşkarlanmadı) | Yoxdur | HTML karyera səhifəsi 200 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; cgi-bin/tmp/junk disallowed | Yoxdur | **C** | C — API/RSS yox — HTML siyahı; struktur sabit deyil. |
| 10 | Unibank | AZ | https://www.unibank.az/ | Tapılmadı | Yoxdur | Yoxdur | Tapılmadı | Yoxlanmayıb | 200; query-string disallow-ları var | Yoxdur | **C** | C — karyera səhifəsi tapılmadı — Sitemap-də karyera URL-i yoxdur. |
| 11 | AccessBank | AZ | https://www.accessbank.az/ | https://www.accessbank.az/az/our-bank/vacancies/ | Yoxdur (aşkarlanmadı) | Yoxdur | HTML vakansiya səhifəsi 200 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; admin/test disallowed | Yoxdur | **C** | C — API/RSS yox — Vakansiya səhifəsi var, ATS yoxdur. |
| 12 | Yelo Bank | AZ | https://www.yelobank.az/ | Tapılmadı (404) | Yoxdur | Yoxdur | Əsas sayt 404 | Yoxlanmayıb | 200; Disallow / | Yoxdur | **C** | C — 404 + robots disallow / — Domen/səhifə yoxlanmalıdır. |
| 13 | SOCAR | AZ | https://www.socar.az/ | https://socar.az/az/page/karyera; https://socar.jobs/az/page/karyera | Yoxdur (aşkarlanmadı) | Yoxdur | HTML karyera 200; socar.jobs 200 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; əsas sayt qismən açıq | Yoxdur | **C** | C — API/RSS yox — socar.jobs ayrıca portal ola bilər; hüquqi əlaqə yoxlanmalıdır. |
| 14 | AZAL | AZ | https://www.azal.az/ | https://www.azal.az/az/career (403) | Yoxdur (bloklanıb) | Yoxdur | Bot üçün 403 | Yoxlanmayıb | 200; profile/query disallow-ları var | Yoxdur | **C** | C — 403; API yox — Rəsmi karyera səhifəsi botlara bağlıdır. |
| 15 | AzerGold | AZ | https://azergold.az/ | Tapılmadı (404) | Yoxdur | Yoxdur | Karyera URL-i tapılmadı | Yoxlanmayıb | 200; yalnız bir PDF disallow | Yoxdur | **C** | C — karyera səhifəsi tapılmadı — Sitemap-də karyera URL-i yoxdur. |
| 16 | Baku Steel Company | AZ | https://bakusteel.com/ | https://bakusteel.com/az/pages/karyera-p67; https://bakusteel.com/az/pages/vakansiyalar-p68 | Yoxdur (aşkarlanmadı) | Yoxdur | HTML karyera/vakansiya 200 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; əsas səhifələr açıq | Yoxdur | **C** | C — API/RSS yox — HTML səhifələr; struktur sabit deyil. |
| 17 | Norm Cement | AZ | https://normcement.az/ | Tapılmadı (şəbəkə xətası) | Yoxdur | Yoxdur | TLS/şəbəkə xətası | Yoxlanmayıb | Əlçatmır | Yoxdur | **C** | C — əlçatmır — Sayt arqumenti yoxlanmalıdır; DNS/TLS problemi. |
| 18 | Veyseloglu Group | AZ | https://veyseloglu.com/ | Tapılmadı (şəbəkə xətası) | Yoxdur | Yoxdur | Şəbəkə xətası | Yoxlanmayıb | Əlçatmır | Yoxdur | **C** | C — əlçatmır — Sayt əlçatmır; karyera linki təsdiqlənmədi. |
| 19 | Bravo | AZ | https://bravo.az/ | Tapılmadı (şəbəkə xətası) | Yoxdur | Yoxdur | Şəbəkə xətası | Yoxlanmayıb | Əlçatmır | Yoxdur | **C** | C — əlçatmır — Sayt əlçatmır; karyera linki təsdiqlənmədi. |
| 20 | BestComp Group | AZ | https://www.bestcomp.net/ | Tapılmadı (şəbəkə xətası) | Yoxdur | Yoxdur | Əsas sayt əlçatmır | Yoxlanmayıb | 200; /api/, /admin/, /_next/ disallowed | Yoxdur | **C** | C — əlçatmır; API yox — Yalnız robots 200; sayt yoxlanmadı. |
| 21 | SINAM | AZ | https://www.sinam.net/ | Tapılmadı (404) | Yoxdur | Yoxdur | Karyera URL-i yoxdur | Yoxlanmayıb | 200; administrator/bin/cache disallowed | Yoxdur | **C** | C — karyera səhifəsi tapılmadı — Sitemap-də karyera URL-i yoxdur. |
| 22 | R.I.S.K. Company | AZ | https://www.risk.az/ | Tapılmadı (404) | Yoxdur | Yoxdur | Karyera URL-i yoxdur | Yoxlanmayıb | 404 | Yoxdur | **C** | C — karyera/robots yox — robots.txt 404; karyera səhifəsi tapılmadı. |
| 23 | AzInTelecom | AZ | https://azintelecom.az/ | https://careers.digitalecosystem.az/ (AzInTelecom listed) | SuccessFactors (AZCON shared portal) | SAP SuccessFactors Recruiting API — OAuth/customer/partner | Bəli; portalda login olmadan görünür | SAP SuccessFactors customer/partner terms; kommersiya aqreqasiyası üçün açıq icazə yoxdur | careers.digitalecosystem.az 200; job pages allowed | Yoxdur — yazılı icazə/partner tələb olunur | **B** | B — texniki mümkün; SuccessFactors auth/partner — Öz /career səhifəsi 404; AZCON portalı vasitəsilə. |
| 24 | IDDA | AZ | https://idda.az/ | https://idda.az/az/karyera; https://idda.az/az/karyera/vakansiyalar | Yoxdur (aşkarlanmadı) | Yoxdur | HTML karyera/vakansiya 200 | Rəsmi ToS tapılmadı; yoxlanmayıb | 200; əsas səhifələr açıq | Yoxdur | **C** | C — API/RSS yox — Dövlət qurumu; açıq data/API yoxdur. |
| 25 | KPMG Azerbaijan | AZ | https://kpmg.com/az/ | https://kpmg.com/az/en/home/careers.html; https://kpmg.com/az/en/home/careers/our-vacancies.html | Aşkarlanmadı (qlobal KPMG sistemi ola bilər) | Yoxdur (aşkarlanmadı) | HTML karyera/vakansiya 200 | Rəsmi ToS yoxlanmadı | 200; bəzi search/utm disallow-ları var | Yoxdur | **C** | C — ATS/API təsdiqlənmədi — Qlobal KPMG ATS-i ola bilər; ölkə səviyyəsində yoxlanmalıdır. |

### AZ — sübut linkləri

- **Azercell** — https://careers.digitalecosystem.az/Azercell/ · https://careers.digitalecosystem.az/robots.txt
- **Bakcell** — https://www.bakcell.com/vacancies · https://www.bakcell.com/robots.txt
- **Nar (Azerfon)** — https://nar.az/robots.txt
- **AzerTelecom** — https://www.azertelecom.az/career · https://www.azertelecom.az/robots.txt
- **Azerconnect** — https://www.azerconnect.az/careers · https://www.azerconnect.az/vacancies · https://www.azerconnect.az/robots.txt
- **PASHA Bank** — https://www.pashabank.az/az/hr-karyera-career · https://www.pashabank.az/robots.txt
- **Kapital Bank** — https://careers.bir.az/ · https://www.kapitalbank.az/robots.txt
- **ABB** — https://www.abb-bank.az/robots.txt
- **Bank Respublika** — https://www.bankrespublika.az/az/career · https://www.bankrespublika.az/robots.txt
- **Unibank** — https://www.unibank.az/robots.txt
- **AccessBank** — https://www.accessbank.az/az/our-bank/vacancies/ · https://www.accessbank.az/robots.txt
- **Yelo Bank** — https://www.yelobank.az/robots.txt
- **SOCAR** — https://socar.az/az/page/karyera · https://socar.jobs/az/page/karyera
- **AZAL** — https://www.azal.az/robots.txt
- **AzerGold** — https://azergold.az/robots.txt
- **Baku Steel Company** — https://bakusteel.com/az/pages/karyera-p67 · https://bakusteel.com/robots.txt
- **Norm Cement** — https://normcement.az/
- **Veyseloglu Group** — https://veyseloglu.com/
- **Bravo** — https://bravo.az/
- **BestComp Group** — https://www.bestcomp.net/robots.txt
- **SINAM** — https://www.sinam.net/robots.txt
- **R.I.S.K. Company** — https://www.risk.az/robots.txt
- **AzInTelecom** — https://careers.digitalecosystem.az/ · https://careers.digitalecosystem.az/search/
- **IDDA** — https://idda.az/az/karyera · https://idda.az/az/karyera/vakansiyalar · https://idda.az/robots.txt
- **KPMG Azerbaijan** — https://kpmg.com/az/en/home/careers.html · https://kpmg.com/az/robots.txt

## 4. Beynəlxalq bazar (25 şirkət)

| # | Şirkət | Ölkə | Sayt | Karyera | ATS | API/RSS | Açıq data | ToS | Robots | Kommersiya | Qrup | Uyğunluq / qeyd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | GitLab | US/Remote | https://about.gitlab.com/ | https://about.gitlab.com/jobs/all-jobs/ | Greenhouse (board: gitlab; gitlabcrm = GitLab Prospects) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün açıq icazə yoxdur; yazılı icazə tələb olunur | 200; yalnız search disallow | Yoxdur — yazılı icazə/partner tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — All-remote. Kanonik board 'gitlab' ('Jobs at GitLab'); 'gitlabcrm' ayrı Prospects board-dur. |
| 2 | Zapier | US/Remote | https://zapier.com/ | https://zapier.com/jobs | Ashby (board: zapier) | Ashby public job posting API — no auth; partner feed opt-in | Bəli; board public | Ashby Terms + partner feed docs yoxlanıldı; partner formu və şirkətin opt-in-i tələb olunur | 200; app/login/engine disallow-ları var | Yoxdur — partner müqaviləsi tələb olunur | **B** | B — texniki hazır; partner müqaviləsi gözləyir — Ashby Dedicated Partner Job Feeds üçün Integration Partner Form tələb olunur. |
| 3 | Doist | Remote | https://doist.com/ | https://www.todoist.com/careers | Workable (board: doist) | Workable public jobs/widget API — rate limited | Bəli; Workable səhifəsi 200 | Workable legal/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; əsas səhifələr açıq | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — Karyera səhifəsi Todoist domeninə yönləndirir; Workable board ayrıca mövcuddur. |
| 4 | Remote | Remote | https://remote.com/ | https://remote.com/careers | Greenhouse (board: remotecom) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; əsas səhifələr açıq | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — 'remote' Greenhouse slug General Assembly-ə aiddir; Remote.com üçün 'remotecom' istifadə edin. |
| 5 | Deel | Remote | https://www.deel.com/ | https://www.deel.com/careers/ | Ashby (board: deel) | Ashby public job posting API — no auth; partner feed opt-in | Bəli; board public | Ashby Terms + partner feed docs yoxlanıldı; partner formu və şirkətin opt-in-i tələb olunur | 200; login/partners/admin disallow-ları var | Yoxdur — partner müqaviləsi tələb olunur | **B** | B — texniki hazır; partner müqaviləsi gözləyir — Deel həmçinin başqa şirkətlərin job səhifələrini host edir (məs. Klarna). |
| 6 | Wise | UK | https://wise.jobs/ | https://wise.jobs/ | Greenhouse (board: wise) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; Disallow /jobs?* | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; robots qeydi risklidir — Sayt robots-u /jobs?* bağlayır; yalnız ATS API, sayt crawling yox. |
| 7 | Revolut | UK | https://www.revolut.com/ | https://www.revolut.com/careers/ (403) | Yoxdur (aşkarlanmadı) | Yoxdur | Bot üçün 403 | Yoxlanmayıb | 200; /api/ disallow | Yoxdur | **C** | C — 403; ATS təsdiqlənmədi — Karyera səhifəsi botlara bağlıdır; ATS yoxlanmalıdır. |
| 8 | Monzo | UK | https://monzo.com/ | https://monzo.com/careers | Greenhouse (board: monzo) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; deeplinks/staging disallow-ları var | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — Bank/Fintech; remote və London rolları. |
| 9 | N26 | DE | https://n26.com/ | https://n26.com/en-eu/careers | Greenhouse (board: n26) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; Disallow / | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; robots riski — Sayt robots bütün saytı bağlayır; yalnız ATS API, sayt crawling yox. |
| 10 | Klarna | SE | https://www.klarna.com/ | https://www.klarna.com/international/careers/ | Yoxdur — jobs.deel.com/klarna üçüncü tərəf | Yoxdur | Karyera səhifəsi 200; Deel job səhifəsi | Yoxlanmayıb | 200; query/css disallow-ları var | Yoxdur | **C** | C — ATS/API təsdiqlənmədi — jobs.deel.com/klarna Deel-hosted səhifədir; Klarna ATS-i təsdiqlənmədi. |
| 11 | Spotify | SE | https://www.lifeatspotify.com/ | https://www.lifeatspotify.com/jobs | Lever (board: spotify) | Lever Postings API — public GET; paginated | Bəli; board public | Lever ToS yoxlanıldı: müştəri daxili istifadə; yenidən yayım üçün yazılı icazə yoxdur | 200; /api/, /_next/data/ disallow | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — Lever API 200; Spotify karyera səhifəsi ayrıca brend portalıdır. |
| 12 | Figma | US | https://www.figma.com/ | https://www.figma.com/careers/ | Greenhouse (board: figma) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; Disallow / | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; robots riski — Sayt robots bütün saytı bağlayır; yalnız ATS API, sayt crawling yox. |
| 13 | Notion | US | https://www.notion.com/ | https://www.notion.com/careers | Ashby (board: notion) | Ashby public job posting API — no auth; partner feed opt-in | Bəli; board public | Ashby Terms + partner feed docs yoxlanıldı; partner formu və şirkətin opt-in-i tələb olunur | 200; invite/templates/search disallow-ları var | Yoxdur — partner müqaviləsi tələb olunur | **B** | B — texniki hazır; partner müqaviləsi gözləyir — Ashby board aşkar şəkildə public-dir. |
| 14 | Miro | NL | https://miro.com/ | https://miro.com/careers/ | Ashby (board: miro) | Ashby public job posting API — no auth; partner feed opt-in | Bəli; board public | Ashby Terms + partner feed docs yoxlanıldı; partner formu və şirkətin opt-in-i tələb olunur | 200; admin/index/homepage disallow-ları var | Yoxdur — partner müqaviləsi tələb olunur | **B** | B — texniki hazır; partner müqaviləsi gözləyir — Ashby 'miro' board 200; sayt karyera səhifəsi ayrıca. |
| 15 | Vercel | US | https://vercel.com/ | https://vercel.com/careers | Greenhouse (board: vercel) + Ashby (board: vercel) | Greenhouse Job Board API + Ashby public API — ikisi də 200; kanonik board yoxlanmalıdır | Bəli; hər iki board public | Greenhouse + Ashby sənədləri yoxlanıldı; kommersiya aqreqasiyası üçün yazılı/partner icazə yoxdur | 200; /api/, /oauth disallow | Yoxdur — yazılı/partner icazə tələb olunur | **B** | B — texniki hazır; kanonik board + icazə gözləyir — Həm Greenhouse, həm Ashby Vercel board-u 200 qaytarır; hansının kanonik olduğu Vercel/ATS ilə təsdiqlənməlidir. |
| 16 | Supabase | Remote | https://supabase.com/ | https://supabase.com/careers | Ashby (board: supabase) | Ashby public job posting API — no auth; partner feed opt-in | Bəli; board public | Ashby Terms + partner feed docs yoxlanıldı; partner formu və şirkətin opt-in-i tələb olunur | 200; əsas səhifələr açıq | Yoxdur — partner müqaviləsi tələb olunur | **B** | B — texniki hazır; partner müqaviləsi gözləyir — Remote-friendly open-source şirkəti. |
| 17 | PostHog | Remote | https://posthog.com/ | https://posthog.com/careers | Ashby (board: posthog) | Ashby public job posting API — no auth; partner feed opt-in | Bəli; board public | Ashby Terms + partner feed docs yoxlanıldı; partner formu və şirkətin opt-in-i tələb olunur | 200; əsas səhifələr açıq | Yoxdur — partner müqaviləsi tələb olunur | **B** | B — texniki hazır; partner müqaviləsi gözləyir — Ashby board 200; remote-first. |
| 18 | Linear | Remote | https://linear.app/ | https://linear.app/careers | Ashby (board: linear) | Ashby public job posting API — no auth; partner feed opt-in | Bəli; board public | Ashby Terms + partner feed docs yoxlanıldı; partner formu və şirkətin opt-in-i tələb olunur | 200; /api/, /cdn-cgi/ disallow | Yoxdur — partner müqaviləsi tələb olunur | **B** | B — texniki hazır; partner müqaviləsi gözləyir — Remote-first; Ashby board public. |
| 19 | Cal.com | Remote | https://cal.com/ | https://cal.com/jobs | Yoxdur (aşkarlanmadı) | Yoxdur | Karyera səhifəsi 200; ATS aşkarlanmadı | Yoxlanmayıb | 200; /api/, /md/, /settings disallow | Yoxdur | **C** | C — ATS/API təsdiqlənmədi — Ashby 'cal'/'calcom' 404; ATS təsdiqlənmədi. |
| 20 | Datadog | US | https://www.datadoghq.com/ | https://careers.datadoghq.com/ | Greenhouse (board: datadog) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; əsas səhifələr açıq | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — GH board 200; geniş qlobal ofislər. |
| 21 | Cloudflare | US | https://www.cloudflare.com/ | https://www.cloudflare.com/careers/ | Greenhouse (board: cloudflare) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; əsas səhifələr açıq | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — GH board 200; remote-friendly rollar. |
| 22 | Shopify | CA | https://www.shopify.com/ | https://www.shopify.com/careers | Yoxdur (aşkarlanmadı) | Yoxdur | Karyera səhifəsi 200; ATS aşkarlanmadı | Yoxlanmayıb | 200; authentication/account disallow | Yoxdur | **C** | C — ATS/API təsdiqlənmədi — GH/Lever/Ashby probe-ları 404; ATS yoxlanmalıdır. |
| 23 | Stripe | US | https://stripe.com/ | https://stripe.com/careers | Greenhouse (board: stripe) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; /docs disallow | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — GH board 200; fintech. |
| 24 | Booking.com | NL | https://www.booking.com/ | https://careers.booking.com/ | iCIMS | iCIMS partner/subscription API — auth required | Bəli; karyera səhifəsi 200 | iCIMS Terms/subscription agreement; partner/auth tələb olunur | 200; /api/ disallow | Yoxdur — partner müqaviləsi tələb olunur | **B** | B — texniki mümkün; iCIMS partnerliyi tələb olunur — iCIMS aşkar edildi; public job-board API yoxdur. |
| 25 | Adyen | NL | https://www.adyen.com/ | https://careers.adyen.com/vacancies | Greenhouse (board: adyen) | Greenhouse Job Board API — public GET; rate limited | Bəli; board public | Greenhouse legal hub/API docs yoxlanıldı; kommersiya aqreqasiyası üçün yazılı icazə yoxdur | 200; əsas səhifələr açıq | Yoxdur — yazılı icazə tələb olunur | **B** | B — texniki hazır; yazılı icazə gözləyir — GH board 200; careers.adyen.com/vacancies public. |

### Beynəlxalq — sübut linkləri

- **GitLab** — https://developers.greenhouse.io/job-board.html · https://boards.greenhouse.io/gitlab · https://about.gitlab.com/jobs/all-jobs/
- **Zapier** — https://developers.ashbyhq.com/docs/public-job-posting-api · https://developers.ashbyhq.com/docs/dedicated-partner-job-feeds · https://jobs.ashbyhq.com/zapier
- **Doist** — https://workable.readme.io/reference/jobs · https://apply.workable.com/doist/ · https://www.todoist.com/careers
- **Remote** — https://boards.greenhouse.io/remotecom · https://developers.greenhouse.io/job-board.html · https://remote.com/careers
- **Deel** — https://jobs.ashbyhq.com/deel · https://developers.ashbyhq.com/docs/public-job-posting-api
- **Wise** — https://boards.greenhouse.io/wise · https://wise.jobs/robots.txt
- **Revolut** — https://www.revolut.com/robots.txt
- **Monzo** — https://boards.greenhouse.io/monzo · https://monzo.com/careers
- **N26** — https://boards.greenhouse.io/n26 · https://n26.com/robots.txt
- **Klarna** — https://www.klarna.com/international/careers/ · https://jobs.deel.com/klarna
- **Spotify** — https://api.lever.co/v0/postings/spotify?mode=json · https://github.com/lever/postings-api · https://www.lifeatspotify.com/jobs
- **Figma** — https://boards.greenhouse.io/figma · https://www.figma.com/robots.txt
- **Notion** — https://jobs.ashbyhq.com/notion · https://developers.ashbyhq.com/docs/public-job-posting-api
- **Miro** — https://jobs.ashbyhq.com/miro · https://developers.ashbyhq.com/docs/public-job-posting-api · https://miro.com/careers/
- **Vercel** — https://boards.greenhouse.io/vercel · https://jobs.ashbyhq.com/vercel · https://vercel.com/careers
- **Supabase** — https://jobs.ashbyhq.com/supabase · https://supabase.com/careers
- **PostHog** — https://jobs.ashbyhq.com/posthog · https://posthog.com/careers
- **Linear** — https://jobs.ashbyhq.com/linear · https://linear.app/careers
- **Cal.com** — https://cal.com/jobs · https://cal.com/robots.txt
- **Datadog** — https://boards.greenhouse.io/datadog · https://careers.datadoghq.com/
- **Cloudflare** — https://boards.greenhouse.io/cloudflare · https://www.cloudflare.com/careers/
- **Shopify** — https://www.shopify.com/careers · https://www.shopify.com/robots.txt
- **Stripe** — https://boards.greenhouse.io/stripe · https://stripe.com/careers
- **Booking.com** — https://careers.booking.com/ · https://www.icims.com/legal/terms-of-use/
- **Adyen** — https://boards.greenhouse.io/adyen · https://careers.adyen.com/vacancies

## 5. İlk inteqrasiya üçün 5–10 namizəd (B qrupu, texniki hazır)

1. **GitLab** — Greenhouse `gitlab`; public board; yazılı icazə lazımdır.
2. **Zapier** — Ashby `zapier`; partner feed üçün Ashby Integration Partner Formu.
3. **Remote** — Greenhouse `remotecom`; `remote` slug General Assembly-dir.
4. **Deel** — Ashby `deel`; partner feed opt-in.
5. **Doist** — Workable `doist`; public board.
6. **Monzo** — Greenhouse `monzo`; bank/fintech.
7. **Spotify** — Lever `spotify`; public postings API.
8. **Notion** — Ashby `notion`; partner feed.
9. **Supabase** — Ashby `supabase`; partner feed.
10. **Linear** — Ashby `linear`; partner feed.

Əlavə texniki namizədlər: Datadog, Cloudflare, Stripe, Adyen, Miro, Vercel, PostHog, Booking.com (iCIMS partnerliyi ilə), Azercell/AzInTelecom (SuccessFactors, AZCON portalı).

## 6. Yazılı icazə tələb olunan şirkətlər

B qrupundakı **23 şirkətin hamısı** üçün yazılı icazə/partner müqaviləsi tələb olunur. Xüsusilə:

- **Ashby partner feed:** Zapier, Deel, Notion, Miro, Supabase, PostHog, Linear, Vercel (kanonik board təsdiqlənməlidir).
- **Greenhouse:** GitLab, Remote, Wise, Monzo, N26, Figma, Datadog, Cloudflare, Stripe, Adyen, Vercel (dual).
- **Lever:** Spotify.
- **Workable:** Doist.
- **iCIMS:** Booking.com.
- **SuccessFactors:** Azercell, AzInTelecom (AZCON group).

## 7. Açıq qalan hüquqi suallar

- Kommersiya aqreqasiyası üçün ATS/şirkət müqavilələrində **yenidən yayım (redistribution)** hüququ varmı?
- Vakansiya təsvirinin tam mətni, yoxsa yalnız başlıq + link + qısa sitat?
- Şirkət loqoları və trademark-lar üçün yazılı icazə necə alınacaq?
- Verilənlər bazası hüququ (AZ qanunu) və GDPR üzrə hansı əlavə öhdəliklər var?
- Mənbəyə istinad/attribution formatı hər ATS üçün nədir?
- Bağlanmış vakansiyaların silinməsi və yenilənmə tezliyi (SLA) necə olacaq?
- ABŞ/AB şirkətləri üçün beynəlxalq məlumat ötürülməsi və DPA tələbləri.
- Hüquqşünas təsdiqi olmadan heç bir mənbə aktivləşdirilməyəcək.

## 8. Məhdudiyyətlər

- Bəzi AZ saytları botları bloklayır (Bakcell 429, ABB/AZAL 403); həmin mənbələr üzrə ToS/robots tam yoxlanmayıb.
- `careers.bir.az` Kapital Bank ilə əlaqəsi yazılı təsdiqlənməyib.
- Vercel həm Greenhouse, həm Ashby board-u 200 qaytarır; kanonik board təsdiqlənməlidir.
- Klarna, Cal.com, Shopify, Revolut üçün ATS təsdiqlənmədi.
- **LinkedIn, Indeed və icazəsiz scraping tələb edən platformalar siyahıya daxil edilməyib.**
- Heç bir şirkətə icazə sorğusu göndərilməyib; heç bir mənbə aktivləşdirilməyib.
- Domen/hostinq alınmayıb, ictimai deploy edilməyib, PostgreSQL/Django modelləri və Docker konfiqurasiyası dəyişdirilməyib.
