@echo off
chcp 65001 >nul
title Server - Sexsi Komekci
cd /d "%~dp0"
echo.
echo   Server baslayir. Telefondan giris ucun eyni Wi-Fi-da olun.
echo   Dayandirmaq ucun: Ctrl+C
echo.
python tools\server.py --lan
pause >nul
