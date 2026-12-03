@echo off
REM Genere l'email Fleet & Volumes avec les donnees du moment et l'ENVOIE
REM aux adresses de email_recipients.txt (utilise par la tache du vendredi 14h).
REM Le resultat est note dans email_output\send_log.txt
cd /d "%~dp0"
".venv\Scripts\python.exe" make_email.py --send
