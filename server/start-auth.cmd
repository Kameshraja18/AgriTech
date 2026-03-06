@echo off
setlocal
set "NODE_PATH=%~dp0.node_deps\node_modules"
set "PORT=5050"
node "%~dp0index.js" 1>"%~dp0node-detached.log" 2>&1
