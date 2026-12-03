@echo off
REM Genere l'email Fleet & Volumes et l'ENVOIE aux adresses de
REM email_recipients_monthly.txt (tache du dernier vendredi du mois, 14h).
REM Le resultat est note dans email_output\send_log.txt
cd /d "%~dp0"
".venv\Scripts\python.exe" make_email.py --send --recipients email_recipients_monthly.txt
