# Cloudflare Tunnel (pulsuz, müvəqqəti ictimai URL)

> **Xəbərdarlıq:** Tunel paneli **internetə açır**. Ona görə skript **parol olmadan tunel açmır**.
> URL-i bilən istənilən şəxs giriş ekranını görəcək; parolu bilmirsə heç nəyə çıxışı olmayacaq.

## 1. Nə lazımdır?

| Tələb | Qeyd |
|---|---|
| Backend işlək olsun | `start.ps1` (port **8780**) |
| **Parol təyin edilmiş olsun** | `PAROL-TEYIN.bat` — məcburidir |
| `cloudflared` | `tools\install_cloudflared.ps1` (admin tələb etmir, `tools\bin\` içinə yükləyir) |
| Cloudflare hesabı | **Quick tunnel üçün lazım deyil** |

## 2. Quraşdırma (bir dəfə)

```powershell
cd C:\Users\Emin\Desktop\Sexsi-Komekci\panel-app
powershell -NoProfile -ExecutionPolicy Bypass -File tools\install_cloudflared.ps1
PAROL-TEYIN.bat
```

## 3. İşə salma

```powershell
cd C:\Users\Emin\Desktop\Sexsi-Komekci\panel-app
TUNEL-BASLAT.bat
```

Çıxışda belə bir ünvan görünəcək:

```
İctimai URL:  https://<təsadüfi-ad>.trycloudflare.com
```

- Brauzerdə açın → **giriş ekranı** → parol → panel.
- Dayandırmaq: **Ctrl+C** (və ya pəncərəni bağlamaq).
- `TUNEL-BASLAT.bat` parol yoxdursa **dayanır** (`exit code 2`).

## 4. Nə işləyir, nə işləmir?

| İşləyir | İşləmir |
|---|---|
| Tam panel (bütün tablar) | Xüsusi domen (`panel.example.com`) |
| Parol + sessiya cookie | 24/7 iş — kompüter açıq olmalıdır |
| HTTPS (Cloudflare TLS) | Sabit URL — hər başlatmada dəyişir |
| Mobil brauzer | Çoxistifadəçi/rollar |

## 5. Yoxlama nəticəsi (real test)

Müvəqqəti backend (parol qorunması ilə) + quick tunnel üzərindən:

```
public root                     -> 200
/api/counts (girişsiz)          -> 401
yanlış parol                    -> 401
düzgün parol                    -> 200 (+ cookie)
/api/counts (girişdən sonra)    -> 200
```

Test backend-i, müvəqqəti DB və tunel **dayandırıldı və silindi**.

## 6. Təhlükəsizlik qaydaları

1. **Parolsuz tunel açmırıq** — skript bunu bloklayır.
2. URL-i sosial şəbəkədə/chatda paylaşmayın; təsadüfi addır, amma gizli deyil.
3. Tuneldən istifadə bitəndə **Ctrl+C** ilə bağlayın.
4. Parolu güclü seçin (≥ 12 simvol tövsiyə olunur).
5. `cloudflared.exe` yalnız rəsmi GitHub release-dən yüklənir (`tools\install_cloudflared.ps1`).
6. Log faylları `%TEMP%\panel-tunnel.*`-də saxlanır; URL orada görünür.
7. İstəsəniz Cloudflare panelindən “Access” (Zero Trust) əlavə qat qoya bilərsiniz — bu, **hesab** tələb edir.

## 7. Sabit domen istəsəniz (gələcək)

Bu, Cloudflare hesabı + domen tələb edir (ayrıca təsdiq):

```powershell
cloudflared tunnel login
cloudflared tunnel create panel
cloudflared tunnel route dns panel panel.example.com
cloudflared tunnel run panel
```

Bu halda `docs/TUNNEL.md` genişləndirilməli və config faylı (`config.yml`) əlavə olunmalıdır.

## 8. Xərclər

- Quick tunnel: **0 AZN**.
- Domen + named tunnel: yalnız domen xərci (`.com` ~$10–12/il).
- VPS lazım deyil.
