# Panel autentifikasiyası (lokal)

> Bu, **lokal** autentifikasiyadır. Xarici tunel/VPS yoxdur; məlumat internetə açılmır.

## 1. Nə vaxt aktivdir?

| Vəziyyət | Nəticə |
|---|---|
| `PANEL_APP_PASSWORD` env dəyişəni var | Autentifikasiya **aktiv** (parol env-dən) |
| `panel-app\data\auth.json` mövcuddur | Autentifikasiya **aktiv** (PBKDF2 hash) |
| Heç biri yoxdur | Autentifikasiya **söndürülüb** (lokal dev) |

Default olaraq söndürülüdür ki, mövcud iş axını pozulmasın. Parol təyin etdikdən sonra bütün
`/api/*` sorğuları (auth endpoint-ləri istisna) sessiya tələb edir.

## 2. Parol təyin etmək

```powershell
cd C:\Users\Emin\Desktop\Sexsi-Komekci\panel-app
PAROL-TEYIN.bat
```

Menyu:

| Seçim | Nə edir |
|---|---|
| **1** | Gizli yazılış — **simvollar görünmür**. Bu normaldır, sadəcə yazıb Enter basın. |
| **2** | Görünən yazılış — simvollar ekranda görünür. |
| **3** | **Təsadüfi güclü parol** yaradır və ekranda göstərir (heç nə yazmaq lazım deyil). |
| **4** | Parolu silir (auth söndürülür). |

> Əgər “yazıram, heç nə görünmür” hissi yaranırsa: **1-ci seçimdə bu normaldır** (parol gizli yazılır).
> Zəhmət olmasa **2** və ya **3**-ü seçin.

Birbaşa əmrlər:

```powershell
PAROL-TEYIN.bat --visible     # görünən
PAROL-TEYIN.bat --generate    # təsadüfi parol
PAROL-TEYIN.bat --clear       # söndür
```

Parol **PBKDF2-SHA256, 200 000 iterasiya, 16 bayt salt** ilə hash-lənir; açıq parol saxlanmır.
`data\auth.json` və `data\session_secret` Git-ə düşmür (`.gitignore`).

Env ilə (CI/test üçün):

```powershell
$env:PANEL_APP_PASSWORD = "test1234"
```

## 3. Necə işləyir?

- `POST /api/auth/login` → parol yoxlanılır, **HMAC ilə imzalanmış** stateless token `panel_session`
  cookie-sinə yazılır (HttpOnly, SameSite=Lax, 12 saat).
- `GET /api/auth/status` → `{required, authenticated}`.
- `POST /api/auth/logout` → cookie silinir.
- Middleware: parol təyin edilibsə və sessiya yoxdursa → `401 {"detail": "Giriş tələb olunur"}`.
- **Rate limit:** 60 saniyədə 5 cəhd; artıq cəhd → `429`.

## 4. Frontend

- Açılışda `/api/auth/status` yoxlanılır.
- Lazımdırsa **giriş ekranı** göstərilir (`LoginView`), panel məlumatı yüklənmir.
- Uğurlu girişdən sonra panel adi qaydada yüklənir; topbar-da **⎋ çıxış** düyməsi olur.
- Sessiya bitərsə, növbəti API sorğusu `401` qaytarır və panel yenidən giriş ekranına keçir.

## 5. Təhlükəsizlik qeydləri

- Parol yalnız lokal faylda/env-də; repoya düşmür.
- `panel_session` HttpOnly-dir (JS oxuya bilmir).
- Token imzası `data/session_secret` ilə; fayl silinərsə bütün sessiyalar etibarsız olur.
- HTTPS yoxdur (lokal). İnternetə çıxarılacaqsa **mütləq** TLS + tunel/VPS + ayrıca təsdiq tələb olunur.
- Parolu unutsanız: `PAROL-TEYIN.bat --clear` (auth söndürülür) və ya yeni parol təyin edin.

## 6. Testlər

```powershell
cd panel-app\backend
.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_auth -v
```

Əhatə: status, 401 blok, yanlış parol, giriş+çıxış, rate limit, token tampering, vaxtı keçmiş sessiya,
PBKDF2 parametrləri.
