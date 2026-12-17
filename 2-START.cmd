@echo off
setlocal
cd /d "%~dp0"
title PolicyDesk - Local application

if not exist ".venv\Scripts\python.exe" (
    echo Run 1-SETUP.cmd first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" "scripts\local_launcher.py" %*
set "RESULT=%ERRORLEVEL%"
echo.
if not "%RESULT%"=="0" echo Startup stopped. Keep this window open and copy the error above.
pause
exit /b %RESULT%
