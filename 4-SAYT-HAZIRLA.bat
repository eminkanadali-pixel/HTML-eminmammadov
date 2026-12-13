@echo off
chcp 65001 >nul
title Sayt ucun hazirla
cd /d "%~dp0"
if not exist "deploy" mkdir "deploy"
copy /Y "Panel.html" "deploy\index.html" >nul
echo.
echo   deploy\index.html hazirdir  ^(panelin sayt versiyasi^)
echo.
echo   Novbeti addim:
echo     https://app.netlify.com/drop  acin ve "deploy" qovlugunu surushdurun
start "" https://app.netlify.com/drop
echo.
start "" "deploy"
pause >nul