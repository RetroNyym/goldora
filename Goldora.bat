@echo off
setlocal
cd /d "%~dp0"

if exist "%~dp0dist\Goldora.exe" (
    start "" "%~dp0dist\Goldora.exe"
    exit /b 0
)

rem EXE yoksa kaynaktan baslat (konsol penceresi acmadan)
start "" pythonw "%~dp0app.py"
exit /b 0
