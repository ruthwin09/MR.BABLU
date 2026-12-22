import os
import re
import threading
import queue
import time
from collections import deque

speaking = threading.Event()
lock = threading.Lock()
pipeline = None
last_spoken = 0.0


def speech_blocked():
    return speaking.is_set() or time.monotonic() - last_spoken < .18


def wake(text):
    return re.search(r"\b(?:hey|hi|hay|he)[ ,\-]+(?:bablu|babloo|bublu|babu|bubble|bab lu|bub lu|bab loo|bob lu|bob loo|bub loo)\b[ ,.!?]*", text, re.I)


def load_qwen(size="0.6B", download=False):
    from huggingface_hub import snapshot_download
    path = snapshot_download("Qwen/Qwen3-ASR-"+size, local_files_only=not download, max_workers=2)
    from pathlib import Path
    if not any(Path(path).glob("*.safetensors")):
        raise FileNotFoundError("Qwen speech weights missing. Run Repair-Bablu.cmd.")
    import torch
    from qwen_asr import Qwen3ASRModel
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    return load_cpu_model(Qwen3ASRModel, path, torch)


def load_cpu_model(model, path, torch):
    options = dict(device_map="cpu", max_inference_batch_size=1, max_new_tokens=256)
    try:
        return model.from_pretrained(path, dtype=torch.float32, **options)
    except (RuntimeError, MemoryError) as exc:
        if not isinstance(exc, MemoryError) and not any(
                word in str(exc).lower() for word in ("out of memory", "not enough memory", "cannot allocate memory")):
            raise
    # Release the failed load before retrying with the checkpoint's native precision.
    import gc
    gc.collect()
    return model.from_pretrained(path, dtype=torch.bfloat16, **options)


def transcribe_qwen(model, audio):
    result = model.transcribe(audio=(audio,16000), language=None,
                              context="Bablu, Scout, Google Chrome, YouTube, GitHub, Gmail, Notepad, Raj Shamani")
    return result[0].text.strip() if result else ""


class SpeechGate:
    """Track background level during pauses and keep softer syllables."""
    def __init__(self):
        override = os.getenv("BABLU_RMS")
        self.fixed = float(override) if override else None
        self.noise = .002

    def voiced(self, rms, active):
        threshold = self.fixed or max(.004, min(.03, self.noise * 3))
        if not active and rms < threshold:
            self.noise = .92*self.noise + .08*rms
        return rms > threshold * (.65 if active else 1)


def listen(send, stop, armed):
    try:
        import numpy as np
        import sounddevice as sd
        mode = os.getenv("BABLU_ASR", "0.6B")
        qwen = small = large = None
        if mode in ("0.6B","1.7B"):
            try:
                send("status", "Loading Qwen3-ASR-"+mode)
                qwen = load_qwen(mode)
            except Exception:
                send("status","Qwen unavailable. Trying cached Whisper.")
        if qwen is None:
            from faster_whisper import WhisperModel
            small = WhisperModel("small", device="cpu", compute_type="int8",
                                 cpu_threads=4, local_files_only=True)
        gate = SpeechGate()
        recent = deque(maxlen=5)
        frames = []
        quiet = 0
        # PortAudio keeps draining while the CPU transcribes the previous phrase.
        blocks = queue.Queue(maxsize=120)
        def capture(samples, count, timing, flags):
            item = (time.monotonic(), None if speech_blocked() else samples[:,0].copy(),
                    bool(flags.input_overflow))
            try:
                blocks.put_nowait(item)
            except queue.Full:
                # Never join fragments across a dropped section.
                try:
                    blocks.get_nowait()
                except queue.Empty:
                    pass
                blocks.put_nowait((item[0],None,True))
        with sd.InputStream(samplerate=16000, channels=1, dtype="float32", blocksize=1600,
                            callback=capture) as mic:
            send("status", ("Qwen3-ASR-"+mode if qwen is not None else "Whisper")+" ready")
            while not stop.is_set():
                try:
                    captured,block,overflow = blocks.get(timeout=.25)
                except queue.Empty:
                    continue
                if overflow or block is None or time.monotonic()-captured > 10:
                    frames.clear()
                    recent.clear()
                    if overflow and armed.is_set():
                        send("unclear","")
                    continue
                loud = gate.voiced(float(np.sqrt(np.mean(block**2))),bool(frames))
                if not frames:
                    recent.append(block)
                    if loud:
                        frames.extend(recent)
                        recent.clear()
                        quiet = 0
                    continue
                frames.append(block)
                quiet = 0 if loud else quiet+1
                if quiet < (9 if armed.is_set() else 7) and len(frames) < 180:
                    continue
                # Keep a short tail for final consonants, trim the rest of the pause.
                audio = np.concatenate(frames[:len(frames)-max(0,quiet-2)])
                frames.clear()
                peak = float(np.max(np.abs(audio)))
                if .001 < peak < .25:
                    audio *= min(8., .25/peak)
                active = armed.is_set()
                if qwen is not None:
                    text = transcribe_qwen(qwen, audio)
                else:
                    model = small
                    if active and mode == "turbo":
                        if large is None:
                            large = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8")
                        model = large
                    segments, _ = model.transcribe(audio, beam_size=1, language=None if active else "en",
                                               condition_on_previous_text=False, vad_filter=True)
                    text = "".join(s.text for s in segments).strip()
                if stop.is_set():
                    continue
                if not text:
                    if active:
                        send("unclear","")
                    continue
                # A queued utterance must never approve a later spoken prompt.
                if text.lower().strip(" .!?") == "confirm" and captured <= last_spoken:
                    continue
                hit = wake(text)
                if hit:
                    armed.set()
                    send("wake", "")
                    text = text[hit.end():].strip()
                if armed.is_set() and text and (hit or active):
                    send("command", text)
    except Exception as exc:
        send("offline", str(exc))


def speak(text):
    global pipeline, last_spoken
    import subprocess
    with lock:
        speaking.set()
        try:
            engine = os.getenv("BABLU_TTS", "windows")
            if engine == "piper":
                import tempfile
                import winsound
                import sys
                with tempfile.TemporaryDirectory() as folder:
                    path = os.path.join(folder, "speech.wav")
                    subprocess.run([sys.executable, "-m", "piper", "-m", os.environ["PIPER_MODEL"],
                                    "-f", path], input=text.encode(), check=True, creationflags=0x08000000)
                    winsound.PlaySound(path, winsound.SND_FILENAME)
            elif engine == "kokoro":
                import sounddevice as sd
                from kokoro import KPipeline
                if pipeline is None:
                    pipeline = KPipeline(lang_code="a")
                for _, _, samples in pipeline(text, voice="af_heart"):
                    sd.play(samples.numpy(), 24000, blocking=True)
            else:
                import winsound
                import wave
                import io
                script = r"""
$ErrorActionPreference='Stop'
$t=New-Object -ComObject SAPI.SpObjectToken
$t.SetId('HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices\Tokens\TTS_MS_EN-US_ZIRA_11.0','',$false)
$v=New-Object -ComObject SAPI.SpVoice
$v.Voice=$t
$m=New-Object -ComObject SAPI.SpMemoryStream
$m.Format.Type=22
$v.AudioOutputStream=$m
[void]$v.Speak($env:BABLU_MESSAGE,16)
$b=$m.GetData()
[Console]::OpenStandardOutput().Write($b,0,$b.Length)
"""
                result = subprocess.run(["powershell.exe","-NoProfile","-Command",script],
                       env=dict(os.environ, BABLU_MESSAGE=text), creationflags=0x08000000,
                       capture_output=True, timeout=45)
                if result.returncode or not result.stdout:
                    script = "Add-Type -AssemblyName System.Speech; (New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak($env:BABLU_MESSAGE)"
                    subprocess.run(["powershell.exe","-NoProfile","-Command",script],
                        env=dict(os.environ, BABLU_MESSAGE=text), creationflags=0x08000000, check=True)
                    return
                buf = io.BytesIO()
                with wave.open(buf,"wb") as w:
                    w.setparams((1,2,22050,0,"NONE","NONE"))
                    w.writeframes(result.stdout)
                winsound.PlaySound(buf.getvalue(), winsound.SND_MEMORY | winsound.SND_NODEFAULT)
        finally:
            last_spoken = time.monotonic()
            speaking.clear()
