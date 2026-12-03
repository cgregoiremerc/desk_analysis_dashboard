@echo off
REM Cree (ou met a jour) la tache Windows qui envoie l'email
REM le DERNIER VENDREDI de chaque mois a 14h00 (destinataires : email_recipients_monthly.txt).
cd /d "%~dp0"
set "TASK=Freight desk monthly email"
set "TARGET=%~dp0send_email_monthly.bat"

findstr /v /b "#" email_recipients_monthly.txt | findstr "@" >nul
if errorlevel 1 (
    echo [ERREUR] Aucune adresse dans email_recipients_monthly.txt.
    echo Ajoute l'adresse ^(une par ligne^) puis relance ce fichier.
    pause
    exit /b 1
)

schtasks /Create /TN "%TASK%" /TR "\"%TARGET%\"" /SC MONTHLY /MO LAST /D FRI /ST 14:00 /F
if errorlevel 1 (
    echo.
    echo [ERREUR] La tache n'a pas pu etre creee - voir le message ci-dessus.
    pause
    exit /b 1
)
echo.
echo [OK] L'email sera envoye le dernier vendredi de chaque mois a 14:00 a :
findstr /v /b "#" email_recipients_monthly.txt
echo.
echo Pour arreter cet envoi : lance unschedule_email_monthly.bat
pause
