@echo off
REM Cree (ou met a jour) la tache Windows qui envoie l'email chaque vendredi a 14h00.
cd /d "%~dp0"
set "TASK=Freight desk weekly email"
set "TARGET=%~dp0send_email.bat"

schtasks /Create /TN "%TASK%" /TR "\"%TARGET%\"" /SC WEEKLY /D FRI /ST 14:00 /F
if errorlevel 1 (
    echo.
    echo [ERREUR] La tache n'a pas pu etre creee - voir le message ci-dessus.
    pause
    exit /b 1
)
echo.
echo [OK] L'email sera envoye chaque vendredi a 14:00 a :
type email_recipients.txt | findstr /v /b "#"
echo.
echo Pour modifier les destinataires : edite email_recipients.txt
echo Pour arreter l'envoi automatique : lance unschedule_email.bat
pause
