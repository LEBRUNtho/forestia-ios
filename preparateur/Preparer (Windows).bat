@echo off
chcp 65001 >nul
rem Double-cliquer, puis glisser l'image du CD (.iso, .bin/.cue, .img/.ccd, .7z, .zip) ou son dossier dans la fenetre et appuyer sur Entree.
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
%PY% --version >nul 2>nul || (echo Python 3 est necessaire : https://www.python.org/downloads/ & pause & exit /b 1)
rem outils installes une fois ; le marqueur .venv\.ok n'est pose qu'apres une installation reussie
if not exist .venv\.ok (
  echo Premiere utilisation : installation des outils, une minute, connexion Internet necessaire...
  if exist .venv rmdir /s /q .venv
  %PY% -m venv .venv && .venv\Scripts\pip -q install -r requirements.txt && type nul > .venv\.ok
  if exist .venv\.ok .venv\Scripts\pip -q install -r requirements-musique.txt 2>nul || echo ^(synthetiseur indisponible pour cette version de Python : musiques de Junior muettes^)
)
if not exist .venv\.ok (echo !! Installation des outils impossible. Verifiez la connexion puis relancez. & pause & exit /b 1)
rem SRC et non CD : sous Windows, une variable CD masquerait le dossier courant %%cd%%
set "SRC=%~1"
rem "if not defined" et goto plutot que des tests entre parentheses : un chemin glisse arrive entre guillemets
rem et peut contenir des parentheses (Forestia (CD)), qui casseraient un bloc
if not defined SRC set /p "SRC=Glissez ici l'image du CD (ou son dossier), puis appuyez sur Entree : "
if not defined SRC goto absent
set "SRC=%SRC:"=%"
if exist "%SRC%" goto lancer
:absent
echo !! Introuvable : "%SRC%"
pause
exit /b 1
:lancer
.venv\Scripts\python preparer.py "%SRC%" --sortie "%~dp0apps" && explorer "%~dp0apps"
echo.
pause
