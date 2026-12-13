# Panel-app üçün Cloudflare quick tunnel.
# TƏHLÜKƏSİZLİK: parol təyin edilməyibsə tunel AÇILMIR.
# İstifadə:  .\tools\tunnel.ps1
#            .\tools\tunnel.ps1 -Port 8780
# Dayandırmaq: Ctrl+C

param(
  [int]$Port = 8780,
  [int]$WaitSeconds = 45
)

$ErrorActionPreference = "Stop"

$PanelApp = Split-Path -Parent $PSScriptRoot
$ProjectRoot = Split-Path -Parent $PanelApp
$LocalExe = Join-Path $PanelApp "tools\bin\cloudflared.exe"

function Get-Cloudflared {
  if (Test-Path -LiteralPath $LocalExe) { return $LocalExe }
  $cmd = Get-Command cloudflared -ErrorAction SilentlyContinue
  if ($cmd) { return $cmd.Source }
  return $null
}

function Get-AuthStatus {
  param([int]$P)
  try {
    $r = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$P/api/auth/status" -TimeoutSec 5
    return ($r.Content | ConvertFrom-Json)
  } catch {
    return $null
  }
}

$cfPath = Get-Cloudflared
if (-not $cfPath) {
  Write-Host "[!] cloudflared tapilmadi." -ForegroundColor Red
  Write-Host "    Quraşdırmaq üçün:  panel-app\tools\install_cloudflared.ps1" -ForegroundColor Yellow
  Write-Host "    və ya:             winget install --id Cloudflare.cloudflared -e" -ForegroundColor Yellow
  exit 1
}
$cf = [pscustomobject]@{ Source = $cfPath }

$status = Get-AuthStatus -P $Port
if ($null -eq $status) {
  Write-Host "[!] Backend 127.0.0.1:$Port ünvanında cavab vermir." -ForegroundColor Red
  Write-Host "    Evvelce start.ps1 ile backend-i işe salın." -ForegroundColor Yellow
  exit 1
}

if (-not $status.required) {
  Write-Host ""
  Write-Host "[X] TUNEL AÇILMADI: parol təyin edilməyib." -ForegroundColor Red
  Write-Host "    İctimai ünvana çıxarmaq üçün əvvəlcə parol qoyun:" -ForegroundColor Yellow
  Write-Host "      panel-app\PAROL-TEYIN.bat" -ForegroundColor Cyan
  Write-Host ""
  Write-Host "    Səbəb: tunel URL-i bilən istənilən şəxs panelə girə bilər." -ForegroundColor DarkGray
  exit 2
}

Write-Host "[i] Parol qorunması aktivdir - tunel başladılır." -ForegroundColor Green
Write-Host "[i] URL ictimai olacaq; dostunuzla paylaşmayın." -ForegroundColor Yellow
Write-Host "[i] Dayandırmaq üçün Ctrl+C." -ForegroundColor DarkGray
Write-Host ""

$logOut = Join-Path $env:TEMP "panel-tunnel.out"
$logErr = Join-Path $env:TEMP "panel-tunnel.err"
Remove-Item -LiteralPath $logOut, $logErr -Force -ErrorAction SilentlyContinue

$proc = Start-Process -FilePath $cf.Source `
  -ArgumentList "tunnel", "--url", "http://127.0.0.1:$Port", "--no-autoupdate" `
  -RedirectStandardOutput $logOut -RedirectStandardError $logErr `
  -NoNewWindow -PassThru

$url = $null
$deadline = (Get-Date).AddSeconds($WaitSeconds)
while ((Get-Date) -lt $deadline -and -not $url) {
  Start-Sleep -Milliseconds 700
  foreach ($f in @($logErr, $logOut)) {
    if (Test-Path -LiteralPath $f) {
      $text = Get-Content -LiteralPath $f -Raw -ErrorAction SilentlyContinue
      $m = [regex]::Match($text, "https://[a-z0-9-]+\.trycloudflare\.com")
      if ($m.Success) { $url = $m.Value; break }
    }
  }
  if ($proc.HasExited) { break }
}

if (-not $url) {
  Write-Host "[!] Tunel URL-i alinmadi. cloudflared çıxışı:" -ForegroundColor Red
  Get-Content -LiteralPath $logErr -ErrorAction SilentlyContinue | Select-Object -Last 15
  if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
  exit 1
}

Write-Host ""
Write-Host "==================================================" -ForegroundColor Green
Write-Host "  İctimai URL:  $url" -ForegroundColor Green
Write-Host "  Login lazımdır (parol qorunması aktivdir)." -ForegroundColor Green
Write-Host "==================================================" -ForegroundColor Green
Write-Host ""
Write-Host "[i] Bu URL müvəqqətidir; hər başlatmada dəyişir." -ForegroundColor DarkGray
Write-Host "[i] Kompüter yatırsa/sönürsə tunel dayanır." -ForegroundColor DarkGray
Write-Host ""

try {
  Wait-Process -Id $proc.Id
} finally {
  if (-not $proc.HasExited) {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
  }
  Write-Host "[i] Tunel dayandırıldı." -ForegroundColor DarkGray
}
