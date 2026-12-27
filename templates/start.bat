@echo off
cd /d "%~dp0"
chcp 65001 >nul 2>&1
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONNOUSERSITE=1"
set "PYTHONIOENCODING=utf-8"
set "PY=%~dp0runtime\python\python.exe"
if exist "%PY%" goto :run
echo [ERROR] Bundled runtime\python\python.exe not found.
echo Please extract the full zip archive first.
pause
exit /b 1
:run
"%PY%" launcher.py
if not "%ERRORLEVEL%"=="0" pause
