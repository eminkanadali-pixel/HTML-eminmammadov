@echo off
chcp 65001 >nul
title Sayt ucun hazirla
cd /d "%~dp0"
if not exist "deploy" mkdir "deploy"
echo.
echo   Ictimai versiya hazirlanir (sexsi melumat cixarilir)...
python tools\make_site.py
if errorlevel 1 goto err
echo.
echo   deploy\index.html hazirdir  ^(temizlenmis ictimai versiya^)
echo.
echo   Novbeti addim:
echo     https://app.netlify.com/drop  acin ve "deploy" qovlugunu surushdurun
start "" https://app.netlify.com/drop
echo.
start "" "deploy"
pause >nul
exit /b 0

:err
echo.
echo   XETA: make_site.py islemedi. Panel.html movcuddurmu?
pause >nul
exit /b 1