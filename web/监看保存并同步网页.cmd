@echo off
setlocal
cd /d "%~dp0.."
call "tools\web\run.cmd" web_sync --watch %*
if errorlevel 1 (
    pause
    exit /b 1
)
