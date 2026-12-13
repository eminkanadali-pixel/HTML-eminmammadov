@echo off
setlocal
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo [!] .venv tapilmadi. Evvelce start.ps1 isledin.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 ..\tools\set_password.py %*
if errorlevel 1 (
  echo.
  echo [!] Parol teyin edilmedi.
  pause
  exit /b 1
)
echo.
echo Parolu silmek ucun:  %~nx0 --clear
pause
