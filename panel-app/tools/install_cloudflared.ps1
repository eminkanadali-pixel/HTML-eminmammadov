# Cloudflare Tunnel binary-sini panel-app içine yükləyir (admin tələb etmir).
# Mənbə: https://github.com/cloudflare/cloudflared/releases

$ErrorActionPreference = "Stop"
$PanelApp = Split-Path -Parent $PSScriptRoot
$BinDir = Join-Path $PanelApp "tools\bin"
$Exe = Join-Path $BinDir "cloudflared.exe"
$Url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"

New-Item -ItemType Directory -Force -Path $BinDir | Out-Null

if (Test-Path -LiteralPath $Exe) {
  Write-Host "[i] Artıq mövcuddur: $Exe"
} else {
  Write-Host "[i] Yüklənir: $Url"
  Invoke-WebRequest -Uri $Url -OutFile $Exe -UseBasicParsing
}

& $Exe --version
if ($LASTEXITCODE -ne 0) {
  Write-Host "[!] cloudflared işə düşmür." -ForegroundColor Red
  exit 1
}
Write-Host "[OK] cloudflared hazırdır: $Exe" -ForegroundColor Green
