@echo off
chcp 65001 >nul
title Yenileme - Sexsi Komekci
cd /d "%~dp0"
echo.
echo   Butun menbeler yenilenir (25+ sayt, 600+ elan)...
echo   Bu 40-70 saniye cekir, gozleyin.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "tools\update.ps1"
echo.
echo   Hazirdir. Panel ucun: 1-BASLA-PANEL.bat
pause >nul
