@echo off
setlocal
cd /d "%~dp0"
py -3.11 -c "import tkinter" >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.11 from python.org with Tk and the Python launcher, then try again.
  pause
  exit /b 1
)
if not exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
  where ollama.exe >nul 2>&1
  if errorlevel 1 (
    echo Install and start Ollama from ollama.com first.
    pause
    exit /b 1
  )
)
echo This downloads the configured model packages and weights, potentially tens of GB.
echo Model loading is on demand. Check the report for any missing models.
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0setup.ps1" -All
if errorlevel 1 (
  echo Setup is incomplete. Review the failing stages above. Rerun to retry.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0startup.ps1"
if errorlevel 1 (
  echo Startup registration failed. Run Start-Bablu.cmd manually.
  pause
  exit /b 1
)
echo Close any running Bablu first, then double-click Start-Bablu.cmd.
pause
