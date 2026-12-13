# Bütün keyfiyyət yoxlamaları bir əmrdə:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/check.ps1
# Parametrlər:
#   -SkipE2E    Playwright-i keç
#   -Quick      yalnız lint + typecheck (build/test olmadan)

param(
  [switch]$SkipE2E,
  [switch]$Quick
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "panel-app\backend"
$frontend = Join-Path $root "panel-app\frontend"
$py = Join-Path $backend ".venv\Scripts\python.exe"

function Step([string]$name, [scriptblock]$action) {
  Write-Host ""
  Write-Host "== $name ==" -ForegroundColor Cyan
  & $action
  if ($LASTEXITCODE -ne 0) {
    Write-Host "[FAIL] $name" -ForegroundColor Red
    exit 1
  }
  Write-Host "[OK] $name" -ForegroundColor Green
}

if (-not (Test-Path -LiteralPath $py)) { throw ".venv tapilmadi: $py" }

Push-Location $backend
try {
  Step "Ruff" { & (Join-Path $backend ".venv\Scripts\ruff.exe") check app tests }
  Step "Black" { & (Join-Path $backend ".venv\Scripts\black.exe") --check app tests }
  Step "Backend tests" { & $py -X utf8 -m unittest discover -s tests }
} finally {
  Pop-Location
}

Push-Location $frontend
try {
  Step "ESLint" { & npm.cmd run -s lint }
  Step "Prettier" { & npm.cmd run -s format:check }
  Step "TypeScript" { & npm.cmd run -s typecheck }
  if (-not $Quick) {
    Step "Vitest" { & npm.cmd test --silent }
    Step "Vite build" { & npm.cmd run -s build }
    if (-not $SkipE2E) {
      Step "Playwright E2E" { & npx.cmd playwright test }
    }
  }
} finally {
  Pop-Location
}

Write-Host ""
Write-Host "BÜTÜN YOXLAMALAR KEÇDİ" -ForegroundColor Green
