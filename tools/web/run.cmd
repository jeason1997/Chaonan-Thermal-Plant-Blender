@echo off
setlocal
cd /d "%~dp0..\.."
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PY=blender\tmp\scene-venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
if "%~1"=="web_sync" (
    "%PY%" -B -c "import av, numpy, PIL, scipy" >nul 2>nul
    if errorlevel 1 if exist "%USERPROFILE%\miniconda3\python.exe" set "PY=%USERPROFILE%\miniconda3\python.exe"
)
"%PY%" -B -X utf8 -m tools.web.run %*
exit /b %errorlevel%
