"""Resume missing speech files, then run an offline recognition smoke test."""
import time
import subprocess
from huggingface_hub import hf_hub_download
import numpy as np
import sounddevice as sd
import voice


def speech_sample():
    script = r"""
$ErrorActionPreference='Stop'
$t=New-Object -ComObject SAPI.SpObjectToken
$t.SetId('HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_EN-US_ZIRA_11.0','',$false)
$v=New-Object -ComObject SAPI.SpVoice
$v.Voice=$t
$m=New-Object -ComObject SAPI.SpMemoryStream
$m.Format.Type=18
$v.AudioOutputStream=$m
[void]$v.Speak('Open Google Chrome',16)
$b=$m.GetData()
[Console]::OpenStandardOutput().Write($b,0,$b.Length)
"""
    result=subprocess.run(["powershell.exe","-NoProfile","-Command",script],
                          capture_output=True,check=True,timeout=20)
    return np.frombuffer(result.stdout,dtype="<i2").astype("float32")/32768


def repair():
    for attempt in range(3):
        try:
            hf_hub_download("Qwen/Qwen3-ASR-0.6B","model.safetensors")
            model = voice.load_qwen(download=True)
            break
        except OSError as exc:
            if attempt == 2:
                raise
            print("Download interrupted.", exc)
            time.sleep(2**attempt)
    text = voice.transcribe_qwen(model, speech_sample())
    print("Synthetic speech transcript:",text)
    if "chrome" not in text.lower() or "open" not in text.lower():
        raise RuntimeError("Speech test failed to recognize Open Google Chrome.")
    print("Local ASR inference passed.")
    sd.check_input_settings(samplerate=16000,channels=1,dtype="float32")
    print("Default microphone supports 16 kHz mono.")


if __name__ == "__main__":
    repair()

