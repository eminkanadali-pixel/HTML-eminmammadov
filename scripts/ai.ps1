# Lokal AI vəziyyəti: Ollama serverini yoxlayır/başladır və modelləri göstərir.
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\ai.ps1

$ErrorActionPreference = "Stop"
$exe = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"

if (-not (Test-Path -LiteralPath $exe)) {
  Write-Host "[!] Ollama tapilmadi. Quraşdırma: https://ollama.com/download" -ForegroundColor Red
  exit 1
}

$up = $false
try {
  Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:11434/api/version" -TimeoutSec 3 | Out-Null
  $up = $true
} catch { }

if (-not $up) {
  Write-Host "[i] Ollama serveri basladilir..." -ForegroundColor Yellow
  Start-Process -FilePath $exe -ArgumentList "serve" -WindowStyle Hidden `
    -RedirectStandardOutput (Join-Path $env:TEMP "ollama_serve.out") `
    -RedirectStandardError (Join-Path $env:TEMP "ollama_serve.err")
  Start-Sleep -Seconds 6
}

try {
  $v = (Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:11434/api/version" -TimeoutSec 5).Content
  Write-Host "[OK] Ollama: $v" -ForegroundColor Green
} catch {
  Write-Host "[!] Ollama serveri cavab vermir. Log: %TEMP%\ollama_serve.err" -ForegroundColor Red
}

Write-Host ""
Write-Host "Modellər:" -ForegroundColor Cyan
& $exe list

Write-Host ""
Write-Host "VS Code -> Continue paneli (yan panel) lokal modeli avtomatik istifadə edir." -ForegroundColor DarkGray
Write-Host "Yeni model:  ollama pull qwen2.5-coder:3b" -ForegroundColor DarkGray
