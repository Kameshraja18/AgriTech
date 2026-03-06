@echo off
setlocal
cd /d "%~dp0"
"%~dp0.venv\Scripts\python.exe" app.py 1>"%~dp0flask-detached.log" 2>&1
