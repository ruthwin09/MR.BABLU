@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" goto install
"%PY%" -c "import importlib.util as u; exit(int(not all(u.find_spec(n) for n in ('qwen_asr','numpy','sounddevice','pymupdf','PIL','accelerate'))))"
if errorlevel 1 goto install
set "HF_HUB_DISABLE_XET=1"
set "HF_HUB_DOWNLOAD_TIMEOUT=120"
echo Resuming Qwen3-ASR-0.6B download. Keep this window open.
"%PY%" -u -B repair_speech.py
if errorlevel 1 goto failed
powershell.exe -NoProfile -File "%~dp0startup.ps1"
if errorlevel 1 echo Startup shortcut unchanged. You can still launch manually.
call Start-Bablu.cmd
exit /b
:install
call Install-Qwen-Speech.cmd
exit /b
:failed
echo Speech repair incomplete. Review the error above. Start-Bablu.cmd still supports the Windows fallback.
pause
exit /b 1
