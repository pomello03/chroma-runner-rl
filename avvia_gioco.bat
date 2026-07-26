@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>&1
if not errorlevel 1 (
    py -3 run.py
    exit /b %errorlevel%
)

where python >nul 2>&1
if errorlevel 1 (
    echo [ERRORE] Python 3.10 o successivo non trovato.
    echo Installa Python e poi esegui: python -m pip install -r requirements.txt
    exit /b 1
)

python run.py
exit /b %errorlevel%
