@echo off
cd /d "%~dp0"
set "PY=%~dp0runtime\python\python.exe"
if exist "%PY%" goto :run
echo [ERROR] Bundled runtime\python\python.exe not found.
echo Please extract the full zip archive first.
pause
exit /b 1
:run
"%PY%" launcher.py
if errorlevel 1 pause
