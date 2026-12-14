# Şəxsi Köməkçi 2.0 — Windows masaüstü .exe build skripti
# İstifadə:  powershell -ExecutionPolicy Bypass -File panel-app\desktop\build.ps1
# Nəticə:    panel-app\desktop\dist\SexsiKomekci\SexsiKomekci.exe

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

$distDir = Join-Path $here "dist"
$buildDir = Join-Path $here "build"
$name = "SexsiKomekci"

Write-Host "[i] PyInstaller build..." -ForegroundColor Yellow
$argsList = @(
  "-m", "PyInstaller",
  "--noconfirm", "--clean",
  "--name", $name,
  "--icon", $icon,
  "--distpath", $distDir,
  "--workpath", $buildDir,
  "--specpath", $buildDir,
  "--paths", $backend,
  "--collect-all", "webview",
  "--collect-submodules", "uvicorn",
  "--collect-submodules", "fastapi",
  "--hidden-import", "clr",
  "--hidden-import", "pythonnet",
  "--hidden-import", "app.main"
)
if ($Console) { $argsList += "--console" } else { $argsList += "--windowed" }
$argsList += (Join-Path $here "launcher.py")

& $py @argsList
if ($LASTEXITCODE -ne 0) { throw "PyInstaller ugursuz oldu" }

$exe = Join-Path $distDir "$name\$name.exe"
if (-not (Test-Path -LiteralPath $exe)) { throw "EXE tapilmadi: $exe" }
Write-Host ""
Write-Host "  Hazirdir: $exe" -ForegroundColor Green
Write-Host "  Test:     & '$exe' --check  (log: panel-app\data\desktop.log)" -ForegroundColor DarkGray
