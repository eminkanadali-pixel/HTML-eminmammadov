param(
  [string]$Repo = "eminkanadali-pixel/HTML-eminmammadov",
  [string]$Workflow = "deploy-pages.yml"
)

$ErrorActionPreference = "Stop"

$gh = Get-Command gh -ErrorAction SilentlyContinue
if (-not $gh) {
  Write-Host "[!] GitHub CLI (gh) tapilmadi." -ForegroundColor Red
  exit 1
}

& gh auth status *> $null
if ($LASTEXITCODE -ne 0) {
  Write-Host "[!] gh ile giris yoxdur. 'gh auth login' isledin." -ForegroundColor Red
  exit 1
}

Write-Host "[i] Bulud yenilemesi basladilir: $Repo / $Workflow" -ForegroundColor Cyan
& gh workflow run $Workflow -R $Repo
if ($LASTEXITCODE -ne 0) {
  Write-Host "[!] Workflow basladila bilmedi." -ForegroundColor Red
  exit 1
}

Start-Sleep -Seconds 4
$runId = (& gh run list -R $Repo --workflow $Workflow --limit 1 --json databaseId --jq ".[0].databaseId" 2>$null)
if (-not $runId) {
  Write-Host "[i] Workflow basladildi. 30-90 saniye sonra telefonda PWA-ni yeniden acin." -ForegroundColor Yellow
  exit 0
}

Write-Host "[i] Run #$runId gozlenilir (30-90 saniye)..." -ForegroundColor Cyan
& gh run watch $runId -R $Repo --interval 5 --exit-status *> $null
if ($LASTEXITCODE -eq 0) {
  Write-Host "[OK] Yenilendi! Telefonda PWA ikonunu baglayib yeniden acin." -ForegroundColor Green
} else {
  Write-Host "[!] Workflow ugursuz oldu. Detal: gh run view $runId -R $Repo" -ForegroundColor Red
  exit 1
}
