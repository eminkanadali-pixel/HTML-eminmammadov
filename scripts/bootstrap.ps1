# Layihəni sıfırdan hazırlayır (idempotent):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/bootstrap.ps1
#   -SkipE2E  Playwright brauzerini yükləmə

param([switch]$SkipE2E)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "panel-app\backend"
$frontend = Join-Path $root "panel-app\frontend"
$venvPy = Join-Path $backend ".venv\Scripts\python.exe"

function Step([string]$name, [scriptblock]$action) {
  Write-Host ""
  Write-Host "== $name ==" -ForegroundColor Cyan
  & $action
  if ($LASTEXITCODE -ne 0) { throw "$name ugursuz" }
  Write-Host "[OK] $name" -ForegroundColor Green
}

if (-not (Test-Path -LiteralPath $venvPy)) {
  Step "Python venv" { & python -m venv (Join-Path $backend ".venv") }
}

Push-Location $backend
try {
  Step "Python dependencies" { & $venvPy -m pip install --disable-pip-version-check -r requirements.txt -r requirements-dev.txt }
} finally { Pop-Location }

Push-Location $frontend
try {
  $lock = Join-Path $frontend "package-lock.json"
  if (Test-Path -LiteralPath $lock) {
    Step "npm ci" { & npm.cmd ci --no-audit --no-fund }
  } else {
    Step "npm install" { & npm.cmd install --no-audit --no-fund }
  }
  if (-not $SkipE2E) {
    Step "Playwright chromium" { & npx.cmd playwright install chromium }
  }
} finally { Pop-Location }

$env:Path += ";C:\Program Files\Git\cmd"
Push-Location $root
try {
  Step "pre-commit hooks" { & (Join-Path $backend ".venv\Scripts\pre-commit.exe") install }
} finally { Pop-Location }

Write-Host ""
Write-Host "HAZIR. Sonra: scripts\dev.ps1 (panel) və ya scripts\check.ps1 (tam yoxlama)" -ForegroundColor Green
