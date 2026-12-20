@echo off
setlocal
powershell.exe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0rebuild.ps1" -Task build -Setup -Rebake
if errorlevel 1 (
    pause
    exit /b 1
)
exit /b 0
