@echo off
setlocal
cd /d "%~dp0"
title PolicyDesk - Evaluation

if not exist ".venv\Scripts\python.exe" (
    echo Run 1-SETUP.cmd first.
    pause
    exit /b 1
)

echo 1. BM25 retrieval check: all 50 questions, no API key or model download.
echo 2. RAGAS development run: 10 questions, uses your Groq API quota.
echo.
choice /c 12 /n /m "Choose 1 or 2: "
if errorlevel 255 goto cancelled
if errorlevel 2 goto ragas
if errorlevel 1 goto retrieval
goto cancelled

:retrieval
".venv\Scripts\python.exe" evaluate.py --methods bm25 --split all
goto finish

:ragas
".venv\Scripts\python.exe" evaluate.py --methods dense --split dev --ragas
goto finish

:cancelled
echo Evaluation cancelled.
pause
exit /b 1

:finish
set "RESULT=%ERRORLEVEL%"
echo.
if "%RESULT%"=="0" echo Results are in the outputs folder. Check error and coverage counts before using scores.
if not "%RESULT%"=="0" echo Evaluation stopped. Copy the error above; do not share your API key.
pause
exit /b %RESULT%
