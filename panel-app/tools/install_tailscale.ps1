# Tailscale quraşdırır və növbəti addımları göstərir (admin/UAC tələb edə bilər).
# Sənəd: docs\REMOTE-ACCESS.md

$ErrorActionPreference = "Stop"

function Show-NextSteps {
  Write-Host ""
  Write-Host "  NÖVBƏTİ ADDIMLAR" -ForegroundColor Green
  Write-Host "  ----------------" -ForegroundColor Green
  Write-Host "  1) Tailscale açılıb 'Log in' edin (Google/Microsoft/GitHub hesabı kifayətdir)."
  Write-Host "  2) Noutbukda:  tailscale status   (bu cihazın adını görün)"
  Write-Host "  3) Panel işə salın:  PANELI-BASLAT.bat"
  Write-Host "  4) HTTPS ilə telefondan giriş üçün:"
  Write-Host "       tailscale serve --bg 8780" -ForegroundColor Cyan
  Write-Host "     Sonra ünvan:  https://<cihaz-adı>.<tailnet>.ts.net" -ForegroundColor Cyan
  Write-Host "  5) Telefonda Tailscale quraşdırın və eyni hesabla daxil olun."
  Write-Host ""
  Write-Host "  Yoxlama:  tailscale status" -ForegroundColor DarkGray
  Write-Host "  Serve söndürmək:  tailscale serve --https=443 off" -ForegroundColor DarkGray
}

$cmd = Get-Command tailscale -ErrorAction SilentlyContinue
if ($cmd) {
  Write-Host "[i] Tailscale artiq quraşdırılıb: $($cmd.Source)" -ForegroundColor Green
  & tailscale version
  Show-NextSteps
  exit 0
}

$winget = Get-Command winget -ErrorAction SilentlyContinue
if (-not $winget) {
  Write-Host "[!] winget tapilmadi. Manual quraşdırma:" -ForegroundColor Red
  Write-Host "    https://tailscale.com/download/windows" -ForegroundColor Yellow
  exit 1
}

Write-Host "[i] Tailscale yüklənir (winget)..." -ForegroundColor Yellow
try {
  & winget install --id Tailscale.Tailscale -e --source winget `
    --accept-package-agreements --accept-source-agreements --disable-interactivity
} catch {
  Write-Host "[!] winget quraşdırması alınmadı: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "    Manual: https://tailscale.com/download/windows" -ForegroundColor Yellow
  exit 1
}

$cmd = Get-Command tailscale -ErrorAction SilentlyContinue
if (-not $cmd) {
  $candidates = @(
    "$env:ProgramFiles\Tailscale\tailscale.exe",
    "$env:ProgramFiles(x86)\Tailscale\tailscale.exe"
  )
  foreach ($c in $candidates) {
    if (Test-Path -LiteralPath $c) { $cmd = [pscustomobject]@{ Source = $c }; break }
  }
}

if ($cmd) {
  Write-Host "[OK] Tailscale quraşdırıldı: $($cmd.Source)" -ForegroundColor Green
  & $cmd.Source version
} else {
  Write-Host "[i] Quraşdırma görünür, amma 'tailscale' PATH-də deyil." -ForegroundColor Yellow
  Write-Host "    Terminalı bağlayıb yenidən açın, sonra: tailscale version" -ForegroundColor Yellow
}

Show-NextSteps
