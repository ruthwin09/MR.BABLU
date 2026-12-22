import ctypes
import os
from pathlib import Path
import re
import subprocess
import threading
import time
import voice
import youtube_search


def normalize(text):
    return (text.lower().strip(" .!?").replace("hey bub lu","hey bablu")
            .replace("hey bab loo","hey bablu").replace("in ten seconds","in 10 seconds")
            .replace("in five minutes","in 5 minutes").replace("at three pm","at 3 pm"))


def normalize_command(text):
    text = normalize(text.replace("’","'"))
    text = re.sub(r"^(?:(?:(?:hey )?bablu|please|okay|ok|um|uh|(?:can|could|would) you)[, .]+)+", "", text)
    youtube = youtube_search.request(text)
    if youtube:
        topic, play = youtube
        return ("play first youtube video for " if play else "search youtube for ") + topic
    if not text.startswith(("type ","search ","remind me ")):
        text = re.sub(r"[, ]+(?:please|for me)$", "", text)
    text = re.sub(r"^(?:go to|take me to|bring up|pull up) (google chrome|chrome|youtube|you tube|gmail|github|notepad|calculator|google)$",r"open \1",text)
    text = re.sub(r"^open (?:up )?(?:the )?(?:google )?chrome[, ]+(?:and )?(?:look up|search(?: for)?) (.+)$",r"search chrome for \1",text)
    text = re.sub(r"^open (?:you ?tube)[, ]+(?:and )?search(?: for)? (.+)$",r"search youtube for \1",text)
    text = re.sub(r"^(?:launch|start|open up|run)\s+", "open ", text)
    if not text.startswith("type "):
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"\b(you tube|git hub|g mail|note pad)\b", lambda m:m[0].replace(" ",""), text, count=1) if text.startswith(("open ","search ")) else text
        text = re.sub(r"^search (?:on )?(youtube|google|chrome) (?!for )(.+)$",r"search \1 for \2",text)
        text = re.sub(r"^search (?:for )?(.+) on (youtube|google|chrome)$",r"search \2 for \1",text)
        text = re.sub(r"^open (?:the )?(?:google )?chrome browser$", "open chrome", text)
        if text in ("tell me the time","what's the time","what is the time","tell me what time it is","what time is it now"):
            text = "what time is it"
    text = re.sub(r"^open (?:the )?(google chrome|chrome|browser) and search(?: for)? (.+)$",
                  r"search chrome for \2", text)
    text = re.sub(r"^open the (chrome browser|google chrome browser|chrome|google chrome|browser)$", r"open \1", text)
    if text == "open a browser":
        text = "open browser"
    return text


def receive(text, armed, send):
    text = normalize(text)
    match = voice.wake(text)
    if match:
        armed.set()
        send("wake","")
        text = text[match.end():].strip()
    if text and (match or armed.is_set()):
        send("command",text)


def listen(send, stop, armed):
    delay = 1
    while not stop.is_set():
        started = time.monotonic()
        session(send, stop, armed)
        if stop.is_set():
            return
        send("status","Reconnecting Windows speech")
        if time.monotonic()-started > 20:
            delay = 1
        if stop.wait(delay):
            return
        delay = min(15, delay*2)


def session(send, stop, armed):
    try:
        script = Path(__file__).with_name("listen.ps1").read_text()
        with subprocess.Popen(["powershell.exe","-NoProfile","-NonInteractive","-Command",script],
                              stdout=subprocess.PIPE,text=True,creationflags=0x08000000) as proc:
            def cleanup():
                while proc.poll() is None:
                    if stop.wait(.25):
                        proc.terminate()
                        return
            threading.Thread(target=cleanup,daemon=True).start()
            for line in proc.stdout:
                if stop.is_set():
                    return
                if line.strip()=="ready":
                    send("status","Windows speech ready")
                elif line.strip()=="unclear":
                    if armed.is_set() and not voice.speech_blocked():
                        send("unclear","")
                elif not voice.speech_blocked():
                    receive(line,armed,send)
    except (OSError, subprocess.SubprocessError):
        return


class Approval:
    def __init__(self):
        self.action = None
        self.deadline = 0

    def request(self, action):
        self.action = action
        self.deadline = time.monotonic()+30

    def resolve(self,text):
        action,self.action = self.action,None
        if action and time.monotonic()<self.deadline and normalize(text)=="confirm":
            action()
            return True
        return False


def type_text(text,target,guard=None,cancelled=None,pace=0,progress=None):
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = ctypes.c_void_p
    if not target or target!=user.GetForegroundWindow():
        raise ValueError("The destination changed.")
    if not text.isprintable() or len(text)>240:
        raise ValueError("Use a short single line.")
    class Key(ctypes.Structure):
        _fields_ = [("vk",ctypes.c_ushort),("scan",ctypes.c_ushort),("flags",ctypes.c_uint),
                    ("time",ctypes.c_uint),("extra",ctypes.c_size_t)]
    class Input(ctypes.Structure):
        _fields_ = [("kind",ctypes.c_uint),("key",Key),("padding",ctypes.c_byte*8)]
    raw = text.encode("utf-16-le")
    for i in range(0,len(raw),2):
        unit = int.from_bytes(raw[i:i+2],"little")
        keys = (Input*2)(Input(1,Key(0,unit,4)),Input(1,Key(0,unit,6)))
        if (cancelled and cancelled.is_set()) or (guard and not guard()):
            raise ValueError("Typing stopped because the destination changed or you cancelled.")
        if user.GetForegroundWindow()!=target or user.SendInput(2,keys,ctypes.sizeof(Input))!=2:
            raise ValueError("Typing interrupted.")
        if progress and not 0xD800 <= unit <= 0xDBFF:
            progress(i//2+1)
        if pace:
            if cancelled and cancelled.wait(pace):
                raise ValueError("Typing cancelled.")
            elif not cancelled:
                time.sleep(pace)
