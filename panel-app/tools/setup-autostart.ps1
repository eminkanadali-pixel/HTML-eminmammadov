# PanelApp-i istifadeci daxil olanda avtomatik basladir (Task Scheduler).
# Silmek ucun:  .\tools\setup-autostart.ps1 -Remove

param(
  [string]$TaskName = "PanelApp-AutoStart",
  [switch]$Remove
)

$ErrorActionPreference = "Stop"
$PanelApp = Split-Path -Parent $PSScriptRoot
$watchdog = Join-Path $PanelApp "tools\watchdog.ps1"
$startupDir = [Environment]::GetFolderPath("Startup")
$startupVbs = Join-Path $startupDir "PanelApp-Watchdog.vbs"

if ($Remove) {
  $existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
  if ($existing) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Silindi (Task Scheduler): $TaskName" -ForegroundColor Yellow
  }
  if (Test-Path -LiteralPath $startupVbs) {
    Remove-Item -LiteralPath $startupVbs -Force
    Write-Host "Silindi (Startup): PanelApp-Watchdog.vbs" -ForegroundColor Yellow
  }
  if (-not $existing -and -not (Test-Path -LiteralPath $startupVbs)) {
    Write-Host "Avtomatik başlama qurulmamışdı."
  }
  exit 0
}

if (-not (Test-Path -LiteralPath $watchdog)) { throw "watchdog.ps1 tapilmadi" }

$registered = $false
try {
  $action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$watchdog`"" `
    -WorkingDirectory $PanelApp
  $user = "$env:USERDOMAIN\$env:USERNAME"
  $trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
  $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
    -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries `

  Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings `
    -Description "Panel-app backend watchdog (avtomatik baslama)" -Force -ErrorAction Stop | Out-Null
  Start-ScheduledTask -TaskName $TaskName
  $info = Get-ScheduledTask -TaskName $TaskName
  Write-Host ("[OK] Task Scheduler: {0} | State: {1}" -f $info.TaskName, $info.State) -ForegroundColor Green
  $registered = $true
} catch {
  Write-Host "[i] Task Scheduler alinmadi (admin lazimdir): $($_.Exception.Message)" -ForegroundColor Yellow
}

if (-not $registered) {
  $vbs = @"
Set sh = CreateObject("WScript.Shell")
sh.Run "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File ""$watchdog""", 0, False
"@
  Set-Content -LiteralPath $startupVbs -Value $vbs -Encoding ascii
  Write-Host "[OK] Startup qovluguna elave edildi: $startupVbs" -ForegroundColor Green
  Write-Host "     (Windows acilanda watchdog avtomatik baslayacaq - admin teleb olunmur)" -ForegroundColor DarkGray
  try { Start-Process -FilePath "wscript.exe" -ArgumentList "`"$startupVbs`"" -WindowStyle Hidden } catch { }
}

Write-Host ""
Write-Host "Silmek ucun: powershell -NoProfile -ExecutionPolicy Bypass -File tools\setup-autostart.ps1 -Remove" -ForegroundColor DarkGray
