param([switch]$AI,[switch]$Camera,[switch]$QwenSpeech,[switch]$Piper,[switch]$Kokoro,[switch]$Extras,[switch]$All)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$failures = [Collections.Generic.List[string]]::new()
function Invoke-Stage([string]$label,[scriptblock]$work) {
    Write-Host "Starting $label"
    try {
        & $work
        if ($LASTEXITCODE -ne 0) {throw "Exit code $LASTEXITCODE"}
    } catch {
        $failures.Add($label)
        Write-Warning "$label failed. $_"
    }
}
if (!(Test-Path .venv\Scripts\python.exe)) {
    py -3.11 -m venv .venv
    if ($LASTEXITCODE) { throw 'Install Python 3.11 for Windows first.' }
}
$python = '.\.venv\Scripts\python.exe'
Invoke-Stage 'pip' { & $python -m pip install --upgrade pip }
Invoke-Stage 'Desktop packages' { & $python -m pip install Pillow pymupdf pyautogui pyperclip sounddevice numpy }
Invoke-Stage 'Whisper engine' { & $python -m pip install faster-whisper }
Invoke-Stage 'Whisper small' { & $python -c "from faster_whisper import WhisperModel; WhisperModel('small',device='cpu',compute_type='int8')" }
if ($All) {
    Invoke-Stage 'Whisper turbo' { & $python -c "from faster_whisper.utils import download_model; download_model('large-v3-turbo')" }
}
if ($Camera -or $All) {
    Invoke-Stage 'MediaPipe' { & $python -m pip install mediapipe opencv-python }
    foreach ($task in @('gesture_recognizer','hand_landmarker')) {
        Invoke-Stage $task {
            Invoke-WebRequest -UseBasicParsing -Uri "https://storage.googleapis.com/mediapipe-models/$task/$task/float16/1/$task.task" -OutFile "$task.task"
            & $python -c "from mediapipe.tasks.python import vision; print(vision.HandLandmarker)"
        }
    }
}
if ($Piper -or $All) {
    Invoke-Stage 'Piper package' { & $python -m pip install piper-tts }
    Invoke-Stage 'Piper English voice' { & $python -m piper.download_voices en_US-lessac-medium }
}
if ($Kokoro -or $All) {
    Invoke-Stage 'Kokoro engine' { & $python -m pip install kokoro }
    Invoke-Stage 'Kokoro voice' { & $python -c "from kokoro import KPipeline; next(iter(KPipeline(lang_code='a')('Hello',voice='af_heart')))" }
}
if ($QwenSpeech -or $All) {
    Invoke-Stage 'Qwen ASR' { & $python -m pip install qwen-asr }
    foreach ($size in '0.6B','1.7B') {
        Invoke-Stage "Qwen ASR $size" { & $python -c "from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-ASR-$size', max_workers=2)" }
    }
}
if ($AI -or $Extras -or $All) {
    $ollama = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    if (!(Test-Path $ollama)) { $ollama = 'ollama.exe' }
    $models = @('qwen3.5:4b','qwen2.5-coder:3b')
    if ($Extras -or $All) {
        $models += @('smollm3:3b','qwen2.5-coder:1.5b','phi4-mini','gemma3:4b','moondream','lfm3:1.7b')
    }
    foreach ($model in $models) {
        Invoke-Stage $model { & $ollama pull $model }
    }
}
Invoke-Stage 'Dependency check' { & $python -m pip check }
Invoke-Stage 'Bablu tests' { & $python -m unittest }
Invoke-Stage 'Model checks' { & $python check_models.py }
if ($failures.Count) { throw ("Incomplete stages: " + ($failures -join ', ')) }
Write-Host 'Setup stages complete. Review model checks above before launch.'
