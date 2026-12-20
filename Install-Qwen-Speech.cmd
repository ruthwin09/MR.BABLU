@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto install
if exist "%USERPROFILE%\AppData\Local\Programs\Python\Python311\python.exe" (
  "%USERPROFILE%\AppData\Local\Programs\Python\Python311\python.exe" -m venv .venv
) else (
  py -3.11 -m venv .venv
)
if errorlevel 1 goto failed
:install
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install qwen-asr sounddevice numpy Pillow pymupdf accelerate || goto failed
"%PY%" -m pip check || goto failed
"%PY%" -c "import tkinter, sounddevice, numpy as np, voice; model=voice.load_qwen(download=True); voice.transcribe_qwen(model,np.zeros(16000,dtype=np.float32)); print('Qwen3-ASR-0.6B inference OK'); sounddevice.check_input_settings(samplerate=16000,channels=1,dtype='float32')" || goto failed
echo Ready. Close any running Bablu, then run Start-Bablu.cmd in this folder.
pause
exit /b 0
:failed
echo Setup incomplete. Check the error above before restarting Bablu.
pause
exit /b 1
