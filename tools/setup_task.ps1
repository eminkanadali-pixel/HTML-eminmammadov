# Windows Task Scheduler-e gunluk yenileme tapsirigi qeydiyyatdan kecirir.
#
#   powershell -ExecutionPolicy Bypass -File tools\setup_task.ps1 -Time 09:00
#   powershell -ExecutionPolicy Bypass -File tools\setup_task.ps1 -Remove
#
param(
    [string]$Time = "09:00",
    [string]$Times = "",
    [string]$TaskName = "SexsiKomekciPaneli-Yenile",
    [switch]$Remove
)

$root = Split-Path -Parent $PSScriptRoot
$script = Join-Path $root "tools\update.ps1"

if ($Remove) {
    schtasks.exe /Delete /TN "$TaskName" /F | Out-Null
    Write-Host "Tapsiriq silindi: $TaskName"
    exit 0
}

$python = (Get-Command python.exe).Source
if (-not $python) { Write-Host "python.exe tapilmadi"; exit 1 }

$arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$script`""

$ok = $false
$slots = if ($Times) { $Times -split "," } else { @($Time) }
try {
    $action = New-ScheduledTaskAction -Execute "powershell.exe" `
        -Argument $arguments -WorkingDirectory $root
    $triggers = @()
    foreach ($slot in $slots) {
        $triggers += New-ScheduledTaskTrigger -Daily -At $slot.Trim()
    }
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $triggers `
        -Settings $settings -Description "Sexsi Komekci Panelini avtomatik yenileyir" `
        -Force | Out-Null
    $ok = $true
    Write-Host ("Tapsiriq yaradildi (Register-ScheduledTask): {0} -> {1}" -f $TaskName, ($slots -join ", "))
}
catch {
    Write-Host "Register-ScheduledTask alinmadi: $($_.Exception.Message)"
    try {
        $esc = "powershell.exe " + $arguments.Replace('"', '\"')
        schtasks.exe /Create /SC DAILY /ST $Time /TN "$TaskName" /TR "$esc" /F | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $ok = $true
            Write-Host "Tapsiriq yaradildi (schtasks): $TaskName  -> her gun $Time"
        }
    }
    catch {
        Write-Host "schtasks de alinmadi."
    }
}

if ($ok) {
    Write-Host ""
    Write-Host "Yoxlamaq ucun : schtasks /Query /TN `"$TaskName`" /V /FO LIST"
    Write-Host "Derhal sinaq  : schtasks /Run   /TN `"$TaskName`""
    Write-Host "Silmek ucun   : powershell -File tools\setup_task.ps1 -Remove"
}
else {
    Write-Host ""
    Write-Host "Avtomatik qeydiyyat alinmadi (icaze meselesi). Manual yol:"
    Write-Host "  Win+R -> taskschd.msc -> Create Basic Task"
    Write-Host "  Trigger: Daily, $Time"
    Write-Host "  Action : Start a program -> powershell.exe"
    Write-Host "  Arguments: $arguments"
    exit 1
}
