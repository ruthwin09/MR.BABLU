@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import pymupdf, tkinter" >nul 2>&1
  if not errorlevel 1 (
    start "" ".venv\Scripts\pythonw.exe" "%~dp0bablu.py"
    exit /b
  )
)
py -3.14 -c "import pymupdf, tkinter" >nul 2>&1
if errorlevel 1 (
  echo No usable Python environment. Run Install-Bablu.cmd first.
  pause
  exit /b 1
)
start "" pyw.exe -3.14 "%~dp0bablu.py"
