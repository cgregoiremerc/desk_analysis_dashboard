@echo off
REM Pousse les changements sur GitHub -> Streamlit Cloud redeploie automatiquement (1-2 min)
cd /d "%~dp0"

REM 1) Commit des fichiers modifies (s'il y en a)
set "HASCHANGES="
for /f "delims=" %%i in ('git status --porcelain') do set "HASCHANGES=1"
if defined HASCHANGES (
    echo Fichiers modifies :
    git status --short
    echo.
    set "MSG="
    set /p "MSG=Message du commit (Entree = 'Update dashboard') : "
    call :commit
    if errorlevel 1 goto :error
)

REM 2) Recupere ce qui a ete ajoute sur GitHub entre-temps (ex: modif faite sur le site)
echo.
echo Recuperation des changements presents sur GitHub...
git pull --no-rebase --no-edit
if errorlevel 1 goto :conflict

REM 3) Envoi (seulement s'il y a des commits a envoyer)
set "AHEAD=0"
for /f %%n in ('git rev-list --count @{u}..HEAD') do set "AHEAD=%%n"
if "%AHEAD%"=="0" (
    echo.
    echo Rien a envoyer : GitHub est deja a jour.
    pause
    exit /b 0
)
git push
if errorlevel 1 goto :error

echo.
echo [OK] Changements pousses. Streamlit Cloud redeploie l'app dans 1-2 minutes.
set "ONLINE_URL="
if exist "online_url.txt" set /p ONLINE_URL=<online_url.txt
if defined ONLINE_URL (
    echo Lien en ligne : %ONLINE_URL%
    start "" "%ONLINE_URL%"
)
pause
exit /b 0

:commit
if "%MSG%"=="" set "MSG=Update dashboard"
git add .
git commit -m "%MSG%"
exit /b %errorlevel%

:conflict
echo.
echo [ERREUR] Les changements de GitHub entrent en conflit avec les tiens.
echo Rien n'a ete envoye. Envoie-moi le message ci-dessus.
pause
exit /b 1

:error
echo.
echo [ERREUR] Le push a echoue - voir le message ci-dessus.
pause
exit /b 1
