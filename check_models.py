"""Run explicitly after setup. Uses a synthetic image, never a screenshot."""
import base64
import importlib.util
import io
import json
from pathlib import Path
import time
import brain


def check(model,kind):
    image = None
    prompt = "Reply with just the number 8. What is 5 plus 3?"
    if kind == "screen":
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB",(256,256),"red").save(buf,"PNG")
        image = base64.b64encode(buf.getvalue()).decode()
        prompt = "What is the main color? Answer in English."
    if kind == "plan":
        prompt = 'Return this JSON: {"action":"reply","value":"8"}'
    try:
        answer = brain.generate(model,kind,prompt,image)
        if kind=="plan":
            return json.loads(answer)=={"action":"reply","value":"8"}
        return "red" in answer.lower() if image else answer.strip(" .")=="8"
    finally:
        brain.request("generate",dict(model=model,keep_alive=0,stream=False))


if __name__=="__main__":
    try:
        tags=brain.inventory()
    except OSError:
        print("Ollama unreachable")
        tags=set()
    seen=set()
    for kind,models in brain.MODELS.items():
        for model in models:
            if model in seen:
                continue
            seen.add(model)
            if model not in tags and model+":latest" not in tags:
                print(model,"unavailable")
                continue
            start=time.monotonic()
            try:
                ok=check(model,kind)
                print(model,"PASS" if ok else "unexpected answer",round(time.monotonic()-start,2),"seconds")
            except Exception as e:
                print(model,"FAIL",e)
    for name in ("faster_whisper","sounddevice","qwen_asr","piper","kokoro","mediapipe"):
        print(name,"package present" if importlib.util.find_spec(name) else "missing")
    for name in ("gesture_recognizer.task","hand_landmarker.task"):
        print(name,"present" if Path(name).is_file() else "missing")
    print("Cached chat path:",brain.local_chat.snapshot())
