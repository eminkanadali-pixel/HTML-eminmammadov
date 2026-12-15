# Şəxsi Köməkçi 2.0 — tam müstəqil Windows .exe (PyInstaller --onefile)
# İstifadə:  powershell -ExecutionPolicy Bypass -File panel-app\desktop\build.ps1
# Nəticə:    panel-app\desktop\dist\SexsiKomekci.exe  (tək fayl; bütün resurslar içində)

param(
  [switch]$SkipFrontend,
  [switch]$Console
)

$ErrorActionPreference = "Stop"
$here = $PSScriptRoot
$panel = Split-Path -Parent $here
$root = Split-Path -Parent $panel
$backend = Join-Path $panel "backend"
$frontend = Join-Path $panel "frontend"
$py = Join-Path $backend ".venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $py)) {
  throw ".venv tapilmadi: $py"
}

if (-not $SkipFrontend) {
  Write-Host "[i] Frontend build edilir..." -ForegroundColor Yellow
  Push-Location $frontend
  try {
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw "npm run build ugursuz oldu" }
  } finally {
    Pop-Location
  }
}

$needPip = $false
& $py -c "import webview, PyInstaller, PIL" 2>$null
if ($LASTEXITCODE -ne 0) { $needPip = $true }
if ($needPip) {
  Write-Host "[i] Desktop asililiqlari qurasdirilir..." -ForegroundColor Yellow
  & $py -m pip install -r (Join-Path $here "requirements-desktop.txt")
  if ($LASTEXITCODE -ne 0) { throw "pip install ugursuz oldu" }
}

$icon = Join-Path $here "app.ico"
if (-not (Test-Path -LiteralPath $icon)) {
  & $py (Join-Path $here "make_icon.py")
  if ($LASTEXITCODE -ne 0) { throw "Ikon yaradilmadi" }
}

Write-Host "[i] Seed resurslari hazirlanir..." -ForegroundColor Yellow
& $py (Join-Path $here "prepare_seed.py")
if ($LASTEXITCODE -ne 0) { throw "Seed hazirlanmadi" }

$seed = Join-Path $here "seed"
$distDir = Join-Path $here "dist"
$buildDir = Join-Path $here "build"
$name = "SexsiKomekci"

Write-Host "[i] PyInstaller (onefile) build..." -ForegroundColor Yellow
$argsList = @(
  "-m", "PyInstaller",
  "--noconfirm", "--clean",
  "--onefile",
  "--name", $name,
  "--icon", $icon,
  "--distpath", $distDir,
  "--workpath", $buildDir,
  "--specpath", $buildDir,
  "--paths", $backend,
  "--collect-all", "webview",
  "--collect-all", "pythonnet",
  "--collect-all", "clr_loader",
  "--collect-submodules", "uvicorn",
  "--collect-submodules", "fastapi",
  "--hidden-import", "clr",
  "--hidden-import", "pythonnet",
  "--hidden-import", "app.main",
  "--add-data", "$seed;seed"
)
$toolModules = @(
  "urllib.request", "urllib.parse", "urllib.error", "urllib.robotparser",
  "http.client", "http.cookies", "http.server", "ssl", "glob", "copy", "typing",
  "email", "email.utils", "email.parser", "email.header", "email.message",
  "html", "html.parser", "html.entities", "xml", "xml.etree.ElementTree",
  "xml.sax", "xml.sax.saxutils", "csv", "sqlite3", "zipfile", "shutil",
  "tempfile", "platform", "mimetypes", "uuid", "secrets", "hashlib", "hmac",
  "base64", "struct", "binascii", "gzip", "zlib", "socket", "selectors",
  "concurrent.futures", "dataclasses", "queue", "subprocess", "threading",
  "logging.handlers", "pathlib", "argparse", "random", "calendar", "locale",
  "textwrap", "unicodedata"
)
foreach ($mod in $toolModules) { $argsList += @("--hidden-import", $mod) }
if ($Console) { $argsList += "--console" } else { $argsList += "--windowed" }
$argsList += (Join-Path $here "launcher.py")

& $py @argsList
if ($LASTEXITCODE -ne 0) { throw "PyInstaller ugursuz oldu" }

$exe = Join-Path $distDir "$name.exe"
if (-not (Test-Path -LiteralPath $exe)) { throw "EXE tapilmadi: $exe" }
Write-Host ""
Write-Host "  Hazirdir: $exe" -ForegroundColor Green
Write-Host "  Test:     & '$exe' --check  (PANEL_HOME mühiti ilə izolə test mümkündür)" -ForegroundColor DarkGray
