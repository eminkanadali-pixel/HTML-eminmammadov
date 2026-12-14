# Paneli yenileyir: 1) canli datani cekir  2) Word faylini yeniden yaradir
# Istifade:  powershell -ExecutionPolicy Bypass -File tools\update.ps1
$ErrorActionPreference = "Stop"
# Python UTF-8 cixisini duzgun oxu (PS 5.1 default olaraq OEM kod sehifesi ile oxuyur)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"

$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root

$log = Join-Path $root "data\update.log"
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

try {
    $out1 = & python "tools\fetch_all.py" 2>&1 | Out-String
    $out2 = & python "tools\make_dashboard.py" 2>&1 | Out-String
    $out3 = & python "tools\make_site.py" 2>&1 | Out-String
    $out4 = & python "tools\make_panel_docx.py" 2>&1 | Out-String
    $out5 = & python "tools\notify_telegram.py" 2>&1 | Out-String

    Add-Content -LiteralPath $log -Value "[$stamp] OK`n$out1$out2$out3$out4$out5" -Encoding utf8
    Write-Host "Paneli yenilendi: $stamp"
    exit 0
}
catch {
    Add-Content -LiteralPath $log -Value "[$stamp] XETA: $($_.Exception.Message)" -Encoding utf8
    Write-Host "Xeta: $($_.Exception.Message)"
    exit 1
}
