@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "tools\build.ps1" %*
if errorlevel 1 (
    pause
    exit /b 1
)
exit /b 0
