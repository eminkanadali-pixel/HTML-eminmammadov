@echo off
chcp 65001 >nul
title Testler - Sexsi Komekci
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
python -X utf8 -m unittest discover -s tests -v
set RC=%ERRORLEVEL%
echo.
if "%RC%"=="0" (echo BUTUN TESTLER KECDI) else (echo TEST XETALARI: %RC%)
pause >nul
exit /b %RC%
