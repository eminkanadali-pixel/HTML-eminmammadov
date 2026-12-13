@echo off
chcp 65001 >nul
title Yedek - Sexsi Komekci
cd /d "%~dp0"
echo.
echo   Butun layihenin yedeyi yaradilir (ZIP)...
echo   (Token tehlukesizlik ucun yedege DAXIL EDILMIR)
echo.
python tools\make_backup.py
echo.
echo   (Enter basin)
pause >nul
