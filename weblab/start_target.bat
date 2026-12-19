@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PORT=8765"
set "PYTHON=%CD%\.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
  echo Creation de l'environnement Python...
  python -m venv .venv
  if errorlevel 1 (
    echo ERREUR: Python est introuvable. Installe Python 3 et reessaie.
    pause
    exit /b 1
  )
)

"%PYTHON%" -c "import flask, requests, pytest" >nul 2>&1
if errorlevel 1 (
  echo Installation des dependances...
  "%PYTHON%" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo ERREUR: installation des dependances impossible.
    pause
    exit /b 1
  )
)

powershell -NoProfile -Command "try { $h=Invoke-RestMethod 'http://127.0.0.1:%PORT%/health' -TimeoutSec 2; if ($h.profile -eq 'AUTONOME') { exit 0 } else { exit 2 } } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 goto app_ready
if errorlevel 2 (
  echo ERREUR: le port %PORT% est utilise par une autre version de WebSecLab.
  echo Ferme la fenetre du serveur deja actif, puis relance ce script.
  pause
  exit /b 2
)

echo Demarrage de l'application WebSec...
start "WebSec - Application autonome" cmd /k ""%PYTHON%" "%CD%\run_target.py" --port %PORT%"
echo Attente du serveur...
powershell -NoProfile -Command "$ready=$false; for ($i=0; $i -lt 30; $i++) { try { $h=Invoke-RestMethod 'http://127.0.0.1:%PORT%/health' -TimeoutSec 1; if ($h.profile -eq 'AUTONOME') { $ready=$true; break } } catch { Start-Sleep -Seconds 1 } }; if ($ready) { exit 0 } else { exit 1 }" >nul 2>&1
if errorlevel 1 (
  echo ERREUR: le serveur n'a pas repondu. Consulte sa fenetre.
  pause
  exit /b 1
)

:app_ready
echo Application autonome disponible sur http://127.0.0.1:%PORT%/
start "" "http://127.0.0.1:%PORT%/"
echo Le serveur reste ouvert dans sa fenetre dediee.
pause
