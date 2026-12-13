@echo off
setlocal
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo [!] .venv tapilmadi. Evvelce start.ps1 isledin.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 -m app.backup
if errorlevel 1 (
  echo [!] Yedek alinmadi.
  pause
  exit /b 1
)
echo.
echo [OK] Yedek YEDEKLER qovluguna yazildi.
pause
