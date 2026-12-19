@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set "PYTHON=%CD%\.venv\Scripts\python.exe"
set "PORT=8770"

if not exist "%PYTHON%" (
  echo Creation de l'environnement Python du Lab...
  python -m venv .venv
  if errorlevel 1 (
    echo ERREUR: Python est introuvable. Installe Python 3 et reessaie.
    pause
    exit /b 1
  )
)

"%PYTHON%" -c "import flask, requests, reportlab" >nul 2>&1
if errorlevel 1 (
  echo Installation des dependances du Lab...
  "%PYTHON%" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo ERREUR: installation des dependances impossible.
    pause
    exit /b 1
  )
)

powershell -NoProfile -Command "try { $h=Invoke-RestMethod 'http://127.0.0.1:%PORT%/health' -TimeoutSec 2; if ($h.service -eq 'Lab' -and $h.ui_version -eq 2) { exit 0 } else { exit 2 } } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 goto lab_ready
if errorlevel 2 (
  echo ERREUR: une ancienne version ou une autre application utilise le port %PORT%.
  echo Ferme la fenetre Security Lab deja ouverte, puis relance ce script.
  pause
  exit /b 2
)

echo Demarrage de l'interface Web du Lab...
start "Security Lab" cmd /k ""%PYTHON%" "%CD%\run_lab.py" --port %PORT%"
powershell -NoProfile -Command "$ready=$false; for ($i=0; $i -lt 30; $i++) { try { $h=Invoke-RestMethod 'http://127.0.0.1:%PORT%/health' -TimeoutSec 1; if ($h.service -eq 'Lab' -and $h.ui_version -eq 2) { $ready=$true; break } } catch { Start-Sleep -Seconds 1 } }; if ($ready) { exit 0 } else { exit 1 }" >nul 2>&1
if errorlevel 1 (
  echo ERREUR: le Lab ne repond pas. Consulte sa fenetre.
  pause
  exit /b 1
)

:lab_ready
echo Interface Lab disponible sur http://127.0.0.1:%PORT%/
start "" "http://127.0.0.1:%PORT%/"
echo Le serveur du Lab reste ouvert dans sa fenetre dediee.
pause
