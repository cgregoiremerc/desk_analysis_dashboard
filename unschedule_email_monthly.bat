@echo off
REM Supprime la tache d'envoi du dernier vendredi du mois.
schtasks /Delete /TN "Freight desk monthly email" /F
pause
