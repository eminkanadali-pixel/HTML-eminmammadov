# İnkişaf mühiti (dev setup)

> Məqsəd: kodlaşdırma üçün maksimum sürət və keyfiyyət — redaktordan testə, lokal AI-dan CI-ya qədər.

## 1. Quraşdırılmış alətlər

| Alət | Versiya / yer | Nə üçün |
|---|---|---|
| Node.js + npm | 22 LTS (container), host 26.x | Frontend build/test |
| Python | 3.12 + `backend\.venv` | Backend |
| Git | 2.5x | Versiya nəzarəti |
| Docker Desktop | 29.x | (gələcək) Postgres/Redis |
| **VS Code** + 10 extension | `Vue.volar`, ESLint, Prettier, Python, Ruff, Playwright, Error Lens, EditorConfig, **Continue**, YAML | Redaktor |
| **ripgrep (`rg`)** | WinGet paketi | Sürətli axtarış |
| **GitHub CLI (`gh`)** | `C:\Program Files\GitHub CLI` | PR/issue (gələcək remote) |
| **uv** | WinGet paketi | Sürətli Python paket meneceri |
| **pre-commit** | `panel-app\backend\.venv` | Commit-dən əvvəl yoxlama |
| **Ollama + Qwen2.5-Coder** | **0.40.22** (`%LOCALAPPDATA%\Programs\Ollama`) | **Lokal AI köməkçisi** (API açarı yox) |
| `scripts\ai.ps1` | repo | Ollama serverini yoxla/başlat, modelləri göstər |

PATH dəyişiklikləri **yeni terminal** açıldıqdan sonra qüvvəyə minir.

## 2. Hər gün istifadə

```powershell
# İlk dəfə (kompüter dəyişsə və ya repo yeni klonlanarsa)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\bootstrap.ps1

# Paneli başlat (bir proses, 8780)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\dev.ps1

# Backend + Vite (hot reload ilə işləmək üçün)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\dev.ps1 -Dev

# Tam keyfiyyət yoxlaması (lint + test + build + E2E)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check.ps1

# Sürətli yoxlama (E2E/build olmadan)
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check.ps1 -Quick
```

Frontend daxilində:

```powershell
cd panel-app\frontend
npm run check        # lint + format:check + typecheck + test + build
npm run test:e2e     # Playwright
```

## 3. VS Code

- `.vscode/settings.json` — format-on-save (Prettier/Ruff), ESLint fix, Python interpreter avtomatik.
- `.vscode/extensions.json` — tövsiyə olunan 10 extension (VS Code açanda “Install all” təklif edir).
- `.vscode/launch.json` — **F5** ilə:
  - `FastAPI: panel-app (8780)` (debugger, reload),
  - `Vite: frontend (5173)`,
  - `Chrome: panel (debug)`.
- `.vscode/tasks.json` — `Ctrl+Shift+B` ilə tam yoxlama; test tapşırıqları.

## 4. Pre-commit (commit qapısı)

```powershell
cd C:\Users\Emin\Desktop\Sexsi-Komekci
panel-app\backend\.venv\Scripts\pre-commit install
panel-app\backend\.venv\Scripts\pre-commit run --all-files
```

Hook-lar: `ruff --fix`, `black`, frontend `lint + format:check`, trailing-whitespace, EOF, YAML/JSON,
böyük fayl yoxlaması (2 MB). Səhv varsa commit dayanır.

## 5. Lokal AI (Ollama + Continue)

- Ollama `127.0.0.1:11434` üzərində işləyir; **internetə heç nə göndərilmir**.
- Ollama Windows-a girişdə avtomatik başlayır (`HKCU\...\Run` → `ollama app.exe`).
  Manual yoxlama: `scripts\ai.ps1`.
- Modellər: `qwen2.5-coder:3b` (chat/edit/apply), `qwen2.5-coder:1.5b` (sürətli/autocomplete).
- VS Code-da **Continue** paneli (yan panel) → “Panel Local AI” konfiqurasiyası avtomatik yüklənir
  (`%USERPROFILE%\.continue\config.yaml`).

```powershell
ollama list                 # yüklü modellər
ollama pull qwen2.5-coder:3b
ollama run qwen2.5-coder:3b "Bu Vue komponentini izah et"

# Serveri yoxla/başlat + modelləri gör
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ai.ps1
```

**Tövsiyə olunan istifadə:** kiçik refactor, test yazma, xəta izahı, commit mesajı.
Böyük arxitektura qərarları üçün bulud modeli (əgər varsa) daha dəqiqdir.

## 6. Faydalı qısayollar

| Qısayol | Nə edir |
|---|---|
| `Ctrl/Cmd+K` | Command palette (panel daxilində) |
| `/` | Axtarışa fokus |
| `F5` | Debug konfiqurasiyası |
| `Ctrl+Shift+B` | Tam yoxlama task-ı |
| `Ctrl+Shift+P` → “Tasks: Run Test Task” | Backend/frontend testləri |

## 7. Resurslar və limitlər

- RAM 15.6 GB, GPU RTX 3050 **4 GB VRAM**.
- **Vacib:** 4 GB VRAM üçün `OLLAMA_CONTEXT_LENGTH=2048` təyin edildi (user env).
  4096 kontekst VRAM-i aşır və model cavab vermir (donur). 2048 ilə 1.5B model **100% GPU**,
  ~4–5 saniyə cavab verir (8 token), VRAM istifadəsi ~2.4 GB.
- 3B model də 2048 kontekstdə rahat yerləşir; 7B model yavaş olar (CPU-ya düşə bilər).
- Modellər yalnız yükləndikdə RAM/VRAM istifadə edir; `ollama ps` ilə yoxla.
- `uv` gələcəkdə `pip` əvəzinə: `uv pip install -r requirements.txt`.

### Troubleshooting

| Problem | Səbəb | Həll |
|---|---|---|
| Cavab gəlmir / donur | Kontekst 4096, VRAM azdır | `OLLAMA_CONTEXT_LENGTH=2048`, serveri yenidən başlat |
| `api down` | Server işləmir | `scripts\ai.ps1` və ya `ollama serve` |
| Model yoxdur | Pull yarımçıq | `ollama pull qwen2.5-coder:1.5b` |
| Continue cavab vermir | Ollama əlçatmır | `http://127.0.0.1:11434/api/version` yoxla |
