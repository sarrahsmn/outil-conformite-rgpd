@echo off
rem Lance l'outil en mode demo (donnees fictives), sur ce poste uniquement, sans mot de passe.
rem Double-cliquez sur ce fichier. Fermez la fenetre noire pour arreter l'outil.
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
if not exist ".venv\Scripts\python.exe" (
  echo Premiere utilisation : installation de l'environnement Python, patientez...
  %PY% -m venv .venv || goto erreur
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto erreur
)
set APP_ENV=demo
set APP_HOST=127.0.0.1
set APP_CONNEXION_AUTO=1
if not exist "instance\demo\outil_rgpd.sqlite" (
  ".venv\Scripts\python.exe" -m scripts.donnees_demo || goto erreur
)
start "" http://127.0.0.1:8000
".venv\Scripts\python.exe" -m app
goto fin
:erreur
echo.
echo Le lancement a echoue. Copiez le message ci-dessus et envoyez-le a Claude.
pause
:fin
