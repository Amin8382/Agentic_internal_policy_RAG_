@echo off
setlocal
cd /d "%~dp0"
title PolicyDesk - Setup

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" "scripts\windows_setup.py"
    goto finish
)

py -3.12 -c "import sys" >nul 2>&1
if not errorlevel 1 (
    py -3.12 "scripts\windows_setup.py"
    goto finish
)

py -3.11 -c "import sys" >nul 2>&1
if not errorlevel 1 (
    py -3.11 "scripts\windows_setup.py"
    goto finish
)

python -c "import sys; raise SystemExit(0 if sys.version_info[:2] in ((3, 11), (3, 12)) else 1)" >nul 2>&1
if not errorlevel 1 (
    python "scripts\windows_setup.py"
    goto finish
)

echo Python 3.12 or 3.11 was not found.
echo Install Python 3.12 from https://www.python.org/downloads/windows/
echo Include the Python launcher, then run this file again.
echo If you already have it, try: py -0p
pause
exit /b 1

:finish
set "RESULT=%ERRORLEVEL%"
echo.
if not "%RESULT%"=="0" echo Setup stopped. Keep this window open and copy the error above.
pause
exit /b %RESULT%
