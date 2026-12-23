@echo off
setlocal
set "BASE=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not exist "%BASE%" (
  echo Cannot find the Python 3.11 installation. No files moved.
  pause
  exit /b 1
)
cd /d "%TEMP%" || exit /b 1
"%BASE%" -B "%~dp0transfer_bablu.py"
if errorlevel 1 echo Transfer incomplete. Read the message above before retrying.
pause
