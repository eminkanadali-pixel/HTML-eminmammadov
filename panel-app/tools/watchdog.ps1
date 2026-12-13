# Backend-i canlı saxlayır: 60 saniyədən bir yoxlayır, düşübsə yenidən başladır.
# Autostart üçün: tools\setup-autostart.ps1

param(
  [int]$Port = 8780,
  [int]$IntervalSeconds = 60
)

$ErrorActionPreference = "Stop"
$PanelApp = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $PanelApp "backend"
$py = Join-Path $backend ".venv\Scripts\python.exe"
$log = Join-Path $PanelApp "data\watchdog.log"

function Write-Log([string]$msg) {
  $line = "{0} {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $msg
  Add-Content -LiteralPath $log -Value $line -Encoding utf8
}

function Test-Alive {
  try {
    Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$Port/api/health" -TimeoutSec 5 | Out-Null
    return $true
  } catch {
    $resp = $_.Exception.Response
    if ($resp -and $resp.StatusCode.value__ -eq 401) { return $true }
    return $false
  }
}

if (-not (Test-Path -LiteralPath $py)) {
  Write-Log "ERROR .venv tapilmadi: $py"
  exit 1
}

if ((Test-Path -LiteralPath $log) -and ((Get-Item -LiteralPath $log).Length -gt 1MB)) {
  Move-Item -LiteralPath $log -Destination "$log.old" -Force
}

Write-Log "watchdog start port=$Port interval=${IntervalSeconds}s"

while ($true) {
  if (-not (Test-Alive)) {
    Write-Log "backend cavab vermir -> yeniden basladilir"
    $env:PYTHONIOENCODING = "utf-8"
    $env:PYTHONUTF8 = "1"
    Start-Process -FilePath $py `
      -ArgumentList "-X", "utf8", "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$Port" `
      -WorkingDirectory $backend -WindowStyle Hidden `
      -RedirectStandardOutput (Join-Path $PanelApp "data\panel.out") `
      -RedirectStandardError (Join-Path $PanelApp "data\panel.err")
    Start-Sleep -Seconds 8
    if (Test-Alive) { Write-Log "backend berpa olundu" } else { Write-Log "backend hele cavab vermir" }
  }
  Start-Sleep -Seconds $IntervalSeconds
}
