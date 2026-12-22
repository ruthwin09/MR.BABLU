@echo off
setlocal
cd /d "%~dp0"
set "OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if not exist "%OLLAMA%" set "OLLAMA=ollama.exe"
"%OLLAMA%" list >nul 2>&1
if errorlevel 1 (
 start "" /min "%OLLAMA%" serve
 timeout /t 6 >nul
)
"%OLLAMA%" pull gemma3:4b || goto failed
"%OLLAMA%" pull qwen2.5-coder:3b || goto failed
".venv\Scripts\python.exe" -c "import check_models as c; assert c.check('gemma3:4b','screen'); assert c.check('qwen2.5-coder:3b','code'); print('Vision and coding model checks passed.')" || goto failed
pause
exit /b 0
:failed
echo Setup incomplete. Check your connection and Ollama installation.
pause
exit /b 1
