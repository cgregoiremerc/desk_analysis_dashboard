@echo off
REM Supprime la tache d'envoi automatique du vendredi.
schtasks /Delete /TN "Freight desk weekly email" /F
pause
