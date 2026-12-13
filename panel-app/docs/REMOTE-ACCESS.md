# Telefon + noutbuk: fasiləsiz giriş variantları

> **Qısa cavab:** gündəlik istifadə üçün **Tailscale** (pulsuz, şəxsi şəbəkə) ən sabit variantdır.
> Quick tunnel (`*.trycloudflare.com`) yalnız qısa demo üçündür — URL dəyişir və pəncərə bağlananda ölür.

## Müqayisə

| Variant | Sabit ünvan | Telefon | Noutbuk bağlı olmalı? | İctimai? | Xərc | Uyğunluq |
|---|---|---|---|---|---|---|
| **Tailscale** (tövsiyə) | ✅ `https://cihaz.tailnet.ts.net` | ✅ | Bəli (noutbuk işləməlidir) | ❌ yalnız sizin cihazlar | **0** | Gündəlik şəxsi istifadə |
| Cloudflare named tunnel + domen | ✅ `https://panel.sizin-domen` | ✅ | Bəli | ✅ (parol/Access ilə) | domen ~$10/il | İctimai/ailə ilə paylaşma |
| Cloudflare quick tunnel | ❌ hər dəfə dəyişir | ✅ | Bəli | ✅ | 0 | Yalnız qısa test |
| VPS | ✅ | ✅ | **Xeyr** | ✅ | ~$5/ay | 24/7, noutbuk sönülü olsa da |
| LAN (eyni Wi-Fi) | IP dəyişə bilər | ✅ | Bəli | ❌ | 0 | Evdə |

## Variant 1 — Tailscale (pulsuz, tövsiyə)

### Noutbukda (bir dəfə)

```powershell
cd C:\Users\Emin\Desktop\Sexsi-Komekci\panel-app
TAILSCALE-QURASDIR.bat
```

Sonra:
1. Tailscale açılır → **Log in** (Google/Microsoft/GitHub).
2. `tailscale status` — cihaz adını yazın (məs. `emin-laptop`).
3. Panel: `PANELI-BASLAT.bat` (bir proses, `http://127.0.0.1:8780`).
4. HTTPS + telefon üçün:

```powershell
tailscale serve --bg 8780
```

Ünvan: `https://<cihaz-adı>.<tailnet>.ts.net` (məs. `https://emin-laptop.tailXXXX.ts.net`).

### Telefonda (bir dəfə)

1. App Store / Google Play → **Tailscale**.
2. Eyni hesabla daxil ol.
3. Brauzerdə `https://<cihaz-adı>.<tailnet>.ts.net` açın.
4. “Ana ekrana əlavə et” → app kimi işləyir (PWA manifest əlavə olunub).

### Üstünlüklər

- Sabit ünvan (dəyişmir), TLS (HTTPS), parol + sessiya.
- İctimai deyil: yalnız sizin tailnet cihazları görür.
- Domen, VPS, port forwarding lazım deyil.

### Məhdudiyyət

- Noutbuk **açıq və oyaq** olmalıdır. Yatırsa, telefon da çıxış tapmır.
  - Windows: Settings → System → Power → “Sleep: Never” (şəbəkə üçün) və ya cihazı enerjiyə bağlı saxlayın.

## Variant 2 — Cloudflare named tunnel + domen

1. Domen alın (~$10/il) və Cloudflare-ə əlavə edin.
2. `cloudflared tunnel login` → `create panel` → `route dns panel panel.sizin-domen`.
3. Xidmət kimi qur: `cloudflared service install`.
4. Panel parol + istəsəniz Cloudflare Access.

**Üstünlük:** istənilən brauzerdən, domenlə. **Risk:** ictimai ünvandır — parol/Access mütləqdir.

## Variant 3 — VPS (24/7)

- Noutbuk sönülü olsa da işləyir; ~$5/ay.
- `docker compose` və ya `uvicorn` + Nginx; yedəklər vacibdir.

## Variant 4 — LAN (eyni Wi-Fi)

- `PANELI-BASLAT.bat` yalnız `127.0.0.1`-ə bağlayır (təhlükəsiz default).
- LAN-a açmaq üçün ayrıca `--host 0.0.0.0` lazımdır və **parol mütləqdir**; IP dəyişə bilər.

## Noutbukda “həmişə işlək” etmək

```powershell
# 1) Backend + sayt bir prosesdə
PANELI-BASLAT.bat

# 2) Girişdə avtomatik başlama + watchdog (60 s-dən bir yoxlayır)
powershell -NoProfile -ExecutionPolicy Bypass -File tools\setup-autostart.ps1

# Söndürmək
powershell -NoProfile -ExecutionPolicy Bypass -File tools\setup-autostart.ps1 -Remove
```

Watchdog logu: `panel-app\data\watchdog.log`

## Təhlükəsizlik

- Parol mütləq: `PAROL-TEYIN.bat` (seçim 2 və ya 3).
- Tailscale yolunda panel yalnız şəxsi şəbəkədədir — ictimai URL yoxdur.
- Quick tunnel yalnız test üçün; iş bitəndə Ctrl+C.
