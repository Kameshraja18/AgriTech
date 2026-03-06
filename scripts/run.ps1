# Run Farm Assist (Windows PowerShell)
# - Creates venv in .venv if missing
# - Installs top-level requirements
# - Starts Flask app on http://127.0.0.1:5000

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$proj = Split-Path $root -Parent
Set-Location $proj

if (-not (Test-Path '.venv')) {
  py -3 -m venv .venv
}

$venvPython = Join-Path '.venv' 'Scripts' 'python.exe'
$venvPip = Join-Path '.venv' 'Scripts' 'pip.exe'

& $venvPip install --upgrade pip
& $venvPip install -r requirements.txt

$env:FLASK_APP = 'app.py'
$env:FLASK_ENV = 'development'

& $venvPython app.py
