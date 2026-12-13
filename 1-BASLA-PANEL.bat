@echo off
chcp 65001 >nul
title Panel - Sexsi Komekci
cd /d "%~dp0"

rem Server isleyirmi? (port 8765 dinlenirse - he)
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }" >nul 2>&1
if errorlevel 1 (
    echo Server basladilir, gozleyin...
    start "" /min pythonw "tools\server.py"
    timeout /t 4 >nul
)

start "" http://127.0.0.1:8765/
