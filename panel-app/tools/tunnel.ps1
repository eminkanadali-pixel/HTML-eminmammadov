# Panel-app ucun Cloudflare quick tunnel.
# TEHLUKESIZLIK: parol teyin edilmeyibse tunel ACILMIR.
# Istifade:  .\tools\tunnel.ps1
#            .\tools\tunnel.ps1 -Port 8780 -WaitSeconds 60
# Dayandirmaq: Ctrl+C

param(
  [int]$Port = 8780,
  [int]$WaitSeconds = 60
)

$ErrorActionPreference = "Stop"
$PanelApp = Split-Path -Parent $PSScriptRoot
$LocalExe = Join-Path $PanelApp "tools\bin\cloudflared.exe"
$logOut = Join-Path $env:TEMP "panel-tunnel.out"
$logErr = Join-Path $env:TEMP "panel-tunnel.err"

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
  Write-Host "    Qurasdirmaq ucun:  panel-app\tools\install_cloudflared.ps1" -ForegroundColor Yellow
  exit 1
}

$status = Get-AuthStatus -P $Port
if ($null -eq $status) {
  Write-Host "[!] Backend 127.0.0.1:$Port unvaninda cavab vermir." -ForegroundColor Red
  Write-Host "    Evvelce start.ps1 ile backend-i ise salin." -ForegroundColor Yellow
  exit 1
}

if (-not $status.required) {
  Write-Host ""
  Write-Host "[X] TUNEL ACILMADI: parol teyin edilmeyib." -ForegroundColor Red
  Write-Host "    Ictimai unvana cixarmaq ucun evvelce parol qoyun:" -ForegroundColor Yellow
  Write-Host "      panel-app\PAROL-TEYIN.bat" -ForegroundColor Cyan
  Write-Host ""
  Write-Host "    Sebeb: tunel URL-ini bilen istenilen sexs panele gire biler." -ForegroundColor DarkGray
  exit 2
}

Write-Host "[i] Parol qorunmasi aktivdir - tunel basladilir." -ForegroundColor Green
Write-Host "[i] URL ictimai olacaq; dostunuzla paylasmayin." -ForegroundColor Yellow
Write-Host "[i] Dayandirmaq ucun Ctrl+C." -ForegroundColor DarkGray
Write-Host ""

Remove-Item -LiteralPath $logOut, $logErr -Force -ErrorAction SilentlyContinue

$proc = $null
$url = $null
try {
  $proc = Start-Process -FilePath $cfPath `
    -ArgumentList "tunnel", "--url", "http://127.0.0.1:$Port", "--no-autoupdate" `
    -RedirectStandardOutput $logOut -RedirectStandardError $logErr `
    -NoNewWindow -PassThru

  $deadline = (Get-Date).AddSeconds($WaitSeconds)
  $pollEap = $ErrorActionPreference
  $ErrorActionPreference = "Continue"
  try {
    while ((Get-Date) -lt $deadline -and -not $url) {
      Start-Sleep -Milliseconds 700
      foreach ($f in @($logErr, $logOut)) {
        if (-not (Test-Path -LiteralPath $f)) { continue }
        $raw = Get-Content -LiteralPath $f -Raw -ErrorAction SilentlyContinue
        if ([string]::IsNullOrWhiteSpace($raw)) { continue }
        $m = [regex]::Match([string]$raw, 'https://[a-z0-9-]+\.trycloudflare\.com')
        if ($m.Success) { $url = $m.Value; break }
      }
      if ($proc.HasExited) { break }
    }
  } finally {
    $ErrorActionPreference = $pollEap
  }

  if (-not $url) {
    Write-Host "[!] Tunel URL-i alinmadi." -ForegroundColor Red
    if (Test-Path -LiteralPath $logErr) {
      Write-Host "--- cloudflared cixisi ---" -ForegroundColor DarkGray
      Get-Content -LiteralPath $logErr -Tail 15 -ErrorAction SilentlyContinue
    }
    exit 1
  }

  Write-Host ""
  Write-Host "==================================================" -ForegroundColor Green
  Write-Host "  Ictimai URL:  $url" -ForegroundColor Green
  Write-Host "  Login lazimdir (parol qorunmasi aktivdir)." -ForegroundColor Green
  Write-Host "==================================================" -ForegroundColor Green
  Write-Host ""

  $code = "000"
  for ($i = 0; $i -lt 8; $i++) {
    $code = & curl.exe -s -o NUL -w "%{http_code}" --max-time 12 "$url/"
    if ($code -and $code -ne "000") { break }
    Start-Sleep -Milliseconds 1500
  }
  if ($code -and $code -ne "000") {
    Write-Host "[i] Ilk yoxlama: HTTP $code" -ForegroundColor DarkGray
  } else {
    Write-Host "[i] Ilk yoxlama hele cavab vermedi; edge 1-2 deqiqe icinde hazir ola biler." -ForegroundColor Yellow
    Write-Host "    Brauzerde bir az sonra yeniden yoxlayin (000/502 normaldir)." -ForegroundColor DarkGray
  }

  Write-Host "[i] Bu URL muveqqetidir; her baslatmada deyisir." -ForegroundColor DarkGray
  Write-Host "[i] Komputer yatirsa/sonurse tunel dayanir." -ForegroundColor DarkGray
  Write-Host ""

  Wait-Process -Id $proc.Id
} catch {
  Write-Host ""
  Write-Host "[!] Xeta: $($_.Exception.Message)" -ForegroundColor Red
  if (Test-Path -LiteralPath $logErr) {
    Write-Host "--- cloudflared cixisi (son 15 setir) ---" -ForegroundColor DarkGray
    Get-Content -LiteralPath $logErr -Tail 15 -ErrorAction SilentlyContinue
  }
} finally {
  if ($proc -and -not $proc.HasExited) {
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
  }
  Write-Host "[i] Tunel dayandirildi." -ForegroundColor DarkGray
}
