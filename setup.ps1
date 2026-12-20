param([switch]$AI,[switch]$Camera,[switch]$QwenSpeech,[switch]$Piper,[switch]$Kokoro,[switch]$Extras)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Assert-Success {
    if ($LASTEXITCODE -ne 0) { throw "Setup step failed with exit code $LASTEXITCODE" }
}
if (!(Test-Path .venv\Scripts\python.exe)) {
    py -3.11 -m venv .venv
    Assert-Success
}
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install --upgrade pip
Assert-Success
$packages = @('faster-whisper','sounddevice','numpy','Pillow','pymupdf','pyautogui','pyperclip')
if ($Camera) { $packages += @('mediapipe','opencv-python') }
if ($QwenSpeech) { $packages += 'qwen-asr' }
if ($Piper) { $packages += 'piper-tts' }
if ($Kokoro) { $packages += 'kokoro' }
& $python -m pip install @packages
Assert-Success
& $python -m pip check
Assert-Success
& $python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"
Assert-Success
if ($Camera) {
    foreach ($task in @('gesture_recognizer','hand_landmarker')) {
        Invoke-WebRequest -Uri "https://storage.googleapis.com/mediapipe-models/$task/$task/float16/1/$task.task" -OutFile "$task.task"
    }
}
if ($AI -or $Extras) {
    $models = @('qwen3.5:4b','qwen2.5-coder:3b')
    if ($Extras) {
        $models += @('smollm3:3b','qwen2.5-coder:1.5b','phi4-mini','gemma3:4b','moondream','lfm3:1.7b')
    }
    foreach ($model in $models) {
        ollama pull $model
        if ($LASTEXITCODE -ne 0) { Write-Warning "Unavailable: $model. Check Ollama and the tag." }
    }
}
Write-Host 'Launch with .\.venv\Scripts\python.exe bablu.py'
