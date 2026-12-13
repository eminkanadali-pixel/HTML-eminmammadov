@echo off
chcp 65001 >nul
title Telegram qurasdirma - Sexsi Komekci
cd /d "%~dp0"
echo.
echo   Telegram botu qurasdirma sehrbazi
echo.
python tools\tg_wizard.py
echo.
echo   (Enter basin)
pause >nul
