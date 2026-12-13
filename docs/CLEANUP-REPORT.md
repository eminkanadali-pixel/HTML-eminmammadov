# TƏMİZLİK HESABATI (2026-12-13)

## Məqsəd
Əsas məqsəd HTML panelidir. Lazımsız eksperimentləri, köhnə dizayn cəhdlərini və
`platform/` P0 layihəsini işçi qovluqdan çıxarmaq; şəxsi fayllara toxunmamaq.

## Backup

| Nə | Yer |
|---|---|
| Tam layihə (source+data, node_modules xaric) | `YEDEKLER\Sexsi-Komekci-CLEANUP-20261213-115417.zip` |
| SQLite konsistent nüsxə | `YEDEKLER\panel-cleanup-20261213-115417.db` |
| Köhnə `layihe` kalkulyatoru | `YEDEKLER\desktop-layihe-kalkulyator-20261213-115417.zip` |

ZIP bütövlüyü yoxlanıldı. `platform/` source-u bu ZIP-in içindədir.

## Silinən / arxivlənən

| Nə | Nəticə |
|---|---|
| `Sexsi-Komekci/platform/` (P0 Django+Next, ~439 MB) | Docker `down -v`; qovluq silindi; source backup ZIP-də |
| `tools/_legacy/` (köhnə dizayn cəhdləri) | Silindi; backup ZIP-də |
| `__pycache__/`, `*.pyc`, `_check.js` | Silindi |
| `Desktop/layihe/` (Sadə Kalkulyator, 6.6 KB) | ZIP-ləndi və silindi |
| `Desktop/ready for tt/` (boş) | Silindi |

## Toxunulmayanlar

- `Desktop/1/` (73 GB şəxsi foto/video/CV/documents)
- `Desktop/dq/` (imtahan PDF-ləri)
- `Desktop/xalanın faylları/` (media)
- `Desktop/my plan/`, `Desktop/Pvershell kodlari/`, CV/PDF/DOCX faylları
- `YEDEKLER/` (backup-lar)
- `data/panel.db`, `data/telegram.json`, `Panel.html`, Word sənədləri
- `panel-app/` (yeni Vue+FastAPI panel)

## Yekun struktur

```text
Sexsi-Komekci/
├─ Panel.html / bat faylları / Word sənədləri
├─ data/                 # şəxsi baza və snapshot-lar
├─ tools/                # Python alətləri
├─ tests/                # 30 unittest
├─ docs/                 # hesabat, P1 research, arxitektura planı
├─ deploy/               # statik sayt snapshot
└─ panel-app/            # Vue 3 + FastAPI modern panel
```

## İşləyən servislər

- Köhnə HTML panel: `http://127.0.0.1:8765` (200)
- Yeni panel-app backend: `http://127.0.0.1:8780` (200)
- Yeni panel-app frontend: `http://127.0.0.1:5173` (200)
- `platform/` servisləri (3000/8000) **dayandırıldı**.

## Qeyd

`platform/` P0 gələcəkdə lazım olarsa, `Sexsi-Komekci-CLEANUP-...zip`-dən bərpa oluna bilər.
Əsas inkişaf istiqaməti HTML panel və `panel-app`-dir.
