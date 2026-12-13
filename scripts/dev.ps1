# Panel-i inkişaf rejimində başladır:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts/dev.ps1
#   - Prod (yalnız backend, 8780):  scripts/dev.ps1
#   - Dev (backend + Vite):         scripts/dev.ps1 -Dev

param([switch]$Dev)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$panel = Join-Path $root "panel-app"

& powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $panel "tools\start-prod.ps1") -NoBrowser

if ($Dev) {
  $env:VITE_API_TARGET = "http://127.0.0.1:8780"
  Write-Host "[i] Vite dev server: http://127.0.0.1:5173" -ForegroundColor Cyan
  Push-Location (Join-Path $panel "frontend")
  try { & npm.cmd run dev } finally { Pop-Location }
} else {
  Write-Host "[i] Panel: http://127.0.0.1:8780" -ForegroundColor Green
}
