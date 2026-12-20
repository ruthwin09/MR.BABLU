"""Resume missing speech files, then run an offline recognition smoke test."""
import time
import numpy as np
import sounddevice as sd
import voice


def repair():
    for attempt in range(3):
        try:
            model = voice.load_qwen(download=True)
            break
        except OSError as exc:
            if attempt == 2:
                raise
            print("Download interrupted.", exc)
            time.sleep(2**attempt)
    voice.transcribe_qwen(model, np.zeros(16000,dtype=np.float32))
    print("Local ASR inference passed.")
    sd.check_input_settings(samplerate=16000,channels=1,dtype="float32")
    print("Default microphone supports 16 kHz mono.")


if __name__ == "__main__":
    repair()
