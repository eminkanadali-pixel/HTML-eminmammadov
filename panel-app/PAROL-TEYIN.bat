@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo [!] .venv tapilmadi. Evvelce start.ps1 isledin.
  pause
  exit /b 1
)
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1

if not "%~1"=="" (
  ".venv\Scripts\python.exe" -X utf8 ..\tools\set_password.py %*
  pause
  exit /b
)

echo.
echo   PANEL PAROLU
echo   =============
echo   1 - Parolu gizli yaz   (simvollar gorunmez - bu normaldir)
echo   2 - Parolu gorunen yaz (simvollar ekranda goruner)
echo   3 - Tesadufi guclu parol yarat (heç nə yazmaq lazim deyil)
echo   4 - Parolu sil (auth sondurulur)
echo.
set /p SECIM=Secim [1]: 
if "%SECIM%"=="" set SECIM=1

if "%SECIM%"=="1" (
  ".venv\Scripts\python.exe" -X utf8 ..\tools\set_password.py
) else if "%SECIM%"=="2" (
  ".venv\Scripts\python.exe" -X utf8 ..\tools\set_password.py --visible
) else if "%SECIM%"=="3" (
  ".venv\Scripts\python.exe" -X utf8 ..\tools\set_password.py --generate
) else if "%SECIM%"=="4" (
  ".venv\Scripts\python.exe" -X utf8 ..\tools\set_password.py --clear
) else (
  echo.
  echo [!] Yanlis secim.
)

echo.
pause

