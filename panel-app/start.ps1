$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = Join-Path $root "backend\.venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $py)) {
    $py = (Get-Command python.exe).Source
}

Write-Host "Panel API başladılır: http://127.0.0.1:8780"
Start-Process -FilePath $py -ArgumentList "-m","uvicorn","app.main:app","--host","127.0.0.1","--port","8780" `
    -WorkingDirectory (Join-Path $root "backend") -WindowStyle Hidden

Write-Host "Panel frontend başladılır: http://127.0.0.1:5173"
Start-Process -FilePath "npm.cmd" -ArgumentList "run","dev" `
    -WorkingDirectory (Join-Path $root "frontend") -WindowStyle Hidden

Start-Sleep -Seconds 4
Write-Host "Hazır:"
Write-Host "  Frontend : http://127.0.0.1:5173"
Write-Host "  API      : http://127.0.0.1:8780/api/health"
Write-Host "  Swagger  : http://127.0.0.1:8780/docs"
Write-Host "  Köhnə panel: http://127.0.0.1:8765 (toxunulmayıb)"
