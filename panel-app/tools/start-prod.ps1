# Panel-i "bir proses" rejimində işə salır (Vite lazım deyil).
# Frontend əvvəlcədən build olunubsa, FastAPI həm API, həm saytı verir: http://127.0.0.1:8780
# Telefon/noutbuk üçün uzaq giriş: docs\REMOTE-ACCESS.md (Tailscale tövsiyə olunur).

param(
  [switch]$NoBrowser,
  [switch]$Rebuild
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$dist = Join-Path $frontend "dist"
$py = Join-Path $backend ".venv\Scripts\python.exe"
$port = 8780

if (-not (Test-Path -LiteralPath $py)) {
  throw ".venv tapilmadi: $py (evvelce bir defe start.ps1 isledin)"
}

$needBuild = $Rebuild -or -not (Test-Path -LiteralPath (Join-Path $dist "index.html"))
if (-not $needBuild) {
  $src = Get-ChildItem -Path (Join-Path $frontend "src"), (Join-Path $frontend "index.html") -Recurse -File |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
  $built = Get-Item (Join-Path $dist "index.html")
  if ($src -and $src.LastWriteTime -gt $built.LastWriteTime) { $needBuild = $true }
}

if ($needBuild) {
  Write-Host "[i] Frontend build edilir..." -ForegroundColor Yellow
  Push-Location $frontend
  try {
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw "npm run build ugursuz oldu" }
  } finally {
    Pop-Location
  }
}

$alive = $false
try {
  Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$port/api/health" -TimeoutSec 3 | Out-Null
  $alive = $true
} catch {
  $resp = $_.Exception.Response
  if ($resp -and $resp.StatusCode.value__ -eq 401) { $alive = $true }
}

if (-not $alive) {
  Write-Host "[i] Backend basladilir..." -ForegroundColor Yellow
  $env:PYTHONIOENCODING = "utf-8"
  $env:PYTHONUTF8 = "1"
  Start-Process -FilePath $py `
    -ArgumentList "-X", "utf8", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$port" `
    -WorkingDirectory $backend -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $root "data\panel.out") `
    -RedirectStandardError (Join-Path $root "data\panel.err")
  Start-Sleep -Seconds 5
} else {
  Write-Host "[i] Backend artiq isleyir." -ForegroundColor Green
}

$authRequired = Test-Path -LiteralPath (Join-Path $root "data\auth.json")
$url = "http://127.0.0.1:$port"
Write-Host ""
Write-Host "  Panel:  $url" -ForegroundColor Green
Write-Host "  Parol qorunmasi: $(if ($authRequired) { 'AKTIV' } else { 'SONDURULUB (PAROL-TEYIN.bat ile qoyun)' })" -ForegroundColor $(if ($authRequired) { "Green" } else { "Yellow" })
Write-Host "  Swagger: $url/docs" -ForegroundColor DarkGray
Write-Host "  Kohne panel: http://127.0.0.1:8765 (toxunulmayib)" -ForegroundColor DarkGray
Write-Host ""

if (-not $NoBrowser) { Start-Process $url }
