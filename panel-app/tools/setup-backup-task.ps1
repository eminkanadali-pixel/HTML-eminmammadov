# Panel-app gündəlik yedək tapşırığını (Task Scheduler) qurur.
# Silmək üçün:  Unregister-ScheduledTask -TaskName "PanelApp-Yedek" -Confirm:$false

param(
  [string]$TaskName = "PanelApp-Yedek",
  [string]$Time = "21:00"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Python = Join-Path $Root "backend\.venv\Scripts\python.exe"

if (-not (Test-Path -LiteralPath $Python)) {
  throw ".venv tapilmadi: $Python (evvelce start.ps1 isledin)"
}

$Action = New-ScheduledTaskAction -Execute $Python `
  -Argument "-X utf8 -m app.backup" `
  -WorkingDirectory (Join-Path $Root "backend")

$Trigger = New-ScheduledTaskTrigger -Daily -At $Time
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
  -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries `
  -ExecutionTimeLimit (New-TimeSpan -Minutes 15)

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger `
  -Settings $Settings -Description "Panel-app gunluk yedek (SQLite + opportunities)" -Force | Out-Null

$info = Get-ScheduledTask -TaskName $TaskName
Write-Output ("Task: {0} | State: {1} | Next: {2}" -f $info.TaskName, $info.State,
  (Get-ScheduledTaskInfo -TaskName $TaskName).NextRunTime)
