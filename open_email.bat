@echo off
REM Genere l'email Fleet & Volumes (vraies donnees + graphiques)
REM et l'ouvre dans Outlook, sans destinataire.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo L'environnement virtuel .venv n'existe pas encore. Lance d'abord setup_env.bat
    pause
    exit /b 1
)

echo Verification des dependances...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt

".venv\Scripts\python.exe" make_email.py
if errorlevel 1 (
    echo.
    echo [ERREUR] L'email n'a pas pu etre genere - voir le message ci-dessus.
    pause
    exit /b 1
)
timeout /t 5 >nul
