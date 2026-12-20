import ctypes
from ctypes import wintypes
import os
import queue
import re
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from datetime import datetime
from pathlib import Path
from companion import Companion
import actions, brain, hands, voice
from reminders import Agenda, parse

user = ctypes.windll.user32
user.GetForegroundWindow.restype = ctypes.c_void_p
events = queue.Queue()
armed = threading.Event()
mic = camera = None
busy = False
paste_timer = None
review_box = None
target = None
alerts = set()


def send(event, data):
    events.put((event, data))


def worker(fn, *args, result=None):
    def run():
        try:
            value = fn(*args)
            if result:
                send(result, value)
        except Exception as e:
            send("failed" if result else "error", str(e))
    threading.Thread(target=run, daemon=True).start()


def show():
    global target
    if root.state() != "normal":
        target = user.GetForegroundWindow()
    root.deiconify()
    root.lift()


def hide():
    armed.clear()
    root.withdraw()


def wake():
    global deadline
    show()
    pet.react("idle")
    entry.focus_set()
    armed.set()
    deadline = time.monotonic()+18
    status.set("Listening…  •  Say a command" if mic else "Microphone off • Type a command")


def log(text, read=False):
    output.configure(state="normal")
    output.insert("end", str(text)+"\n\n")
    output.see("end")
    output.configure(state="disabled")
    if read and audio.get():
        worker(voice.speak, str(text)[:300])


def toggle_mic():
    global mic
    if mic:
        mic.set()
        mic = None
        armed.clear()
        status.set("Microphone off")
        mic_button.config(text="Start mic")
    else:
        mic = threading.Event()
        mic_button.config(text="Stop mic")
        status.set("Loading Whisper small…")
        worker(voice.listen, send, mic, armed)


def toggle_camera():
    global camera
    if camera:
        camera.set()
        camera = None
        camera_button.config(text="Camera off")
    else:
        camera = threading.Event()
        camera_button.config(text="Stop camera")
        worker(hands.watch, send, camera)


def job(event, fn, *args):
    global busy
    if busy:
        raise ValueError("A model is already working. Try again shortly.")
    busy = {"patch":"coding","plan":"thinking"}.get(event,"scan" if fn is brain.screen else
            {"math":"math","code":"coding","complete":"coding","chat":"chat"}.get(args[0],"thinking"))
    log("Working locally…")
    worker(fn, *args, result=event)


def review(title, body, callback):
    global review_box
    pet.react("review")
    box = review_box = tk.Toplevel(root)
    box.title(title)
    box.attributes("-topmost", True)
    area = scrolledtext.ScrolledText(box, width=85, height=24, wrap="word")
    area.pack(fill="both", expand=True)
    area.insert("1.0", body)
    area.configure(state="disabled")
    def close():
        global review_box
        review_box = None
        box.destroy()
        pet.react("cancelled",1.5)
    box.protocol("WM_DELETE_WINDOW",close)
    def accept():
        close()
        pet.react("idle")
        try:
            callback()
        except Exception as e:
            pet.react("error",3)
            log(e)
    tk.Button(box, text="Cancel", command=close).pack(side="right")
    tk.Button(box, text=title, command=accept).pack(side="right")
    box.grab_set()


def paste(text):
    global paste_timer
    pet.react("typing",5)
    hide()
    def capture():
        global paste_timer
        paste_timer = None
        hwnd = user.GetForegroundWindow()
        if user.GetWindowThreadProcessId(hwnd, None) == ctypes.windll.kernel32.GetCurrentThreadId():
            send("error","Select a different window first.")
            return
        worker(actions.dictate, text, hwnd, result="pasted")
    paste_timer = root.after(3000, capture)


def command(text):
    global paste_timer, review_box
    armed.clear()
    text = text.strip()
    if not text:
        return
    show()
    log("You  /  "+text)
    clean = text.lower().rstrip(".!?")
    if review_box or paste_timer:
        if clean != "cancel":
            log("Finish the pending action or say cancel first.")
            return
        if review_box:
            review_box.destroy()
            review_box = None
        if paste_timer:
            root.after_cancel(paste_timer)
            paste_timer = None
        pet.react("cancelled",1.5)
        return
    pet.react("idle")
    if clean in ("sleep","go to sleep","take a nap"):
        pet.react("sleeping")
        hide()
    elif clean in ("hide","cancel"):
        hide()
    elif clean in ("reminders","list reminders","show reminders"):
        pet.react("clock",3)
        log("\n".join(datetime.fromtimestamp(t).strftime("%a %I:%M %p")+"  "+s
                      for _,t,s in agenda.pending()) or "No reminders scheduled.")
    elif clean.startswith("remind me"):
        when, task = parse(text)
        agenda.add(when, task)
        pet.react("clock",3)
        log(when.strftime("Reminder set for %a %d %b, %I:%M %p — ")+task, True)
    elif clean.startswith("open "):
        app = clean[5:].split()[0]
        actions.launch(clean[5:])
        pet.react({"youtube":"video","gmail":"mail","github":"coding","calculator":"math",
                   "notepad":"typing"}.get(app,"browse"),2.8)
        log("Opening "+clean[5:], True)
    elif clean.startswith("type "):
        value = text[5:]
        review("Paste in 3 seconds", "After approval, click the destination field within 3 seconds. "
               "This replaces the clipboard and pastes into the active window.\n\n"+value, lambda: paste(value))
    elif re.match(r"(fix|debug|repair)\b",clean):
        pet.react("review")
        file = filedialog.askopenfilename(title="Choose the source file to repair")
        if file:
            job("patch",actions.repair,Path(file),text)
        else:
            pet.react("cancelled",1.5)
    elif "screen" in clean:
        if messagebox.askyesno("Screen access","Capture your primary display for local analysis?"):
            hide()
            pet.react("scan",2)
            root.after(400,lambda: send("capture",text))
        else:
            pet.react("cancelled",1.5)
    elif clean.split(" ")[0] in ("chat","math","complete","code","calculate"):
        kind = clean.split(" ")[0]
        job("answer",brain.ask,"math" if kind=="calculate" else kind,text)
    else:
        job("plan",brain.plan,text)


def dispatch(event, data):
    global busy, mic
    if event in ("plan","patch","answer","failed"):
        busy = False
    if event == "pet":
        if data == "fallback":
            pet.fallback()
        elif data == "quit":
            root.destroy()
        elif data == "wake":
            wake()
        else:
            command(data)
    elif event == "status":
        status.set(data)
    elif event == "offline":
        mic = None
        mic_button.config(text="Start mic")
        status.set("Voice unavailable • Type below")
        log(data)
    elif event == "wake":
        wake()
    elif event == "gesture":
        if data == "Closed_Fist":
            hide()
        elif data == "pinch":
            command("list reminders")
        else:
            wake()
    elif event == "command":
        command(data)
    elif event == "capture":
        job("answer",brain.screen,data)
    elif event == "patch":
        path, raw, new, diff = data
        def save():
            backup = actions.apply(path,raw,new)
            pet.react("done",2.5)
            log("Backup: "+str(backup))
        review("Apply repair",str(path)+"\n\n"+diff,save)
    elif event == "pasted":
        pet.react("done",2)
        log("Paste shortcut sent.")
    elif event == "plan":
        action, value = data
        if action == "reply":
            log(value,True)
        elif action == "math":
            job("answer",brain.ask,"math",value)
        elif action == "remind":
            if parse(value) and messagebox.askyesno("Schedule reminder?",value):
                command(value)
        elif action == "type" or messagebox.askyesno("Open application?",value):
            command(action+" "+value)
    else:
        show()
        pet.react("happy" if event=="answer" else "error",2.1)
        log(data,event=="answer")


def poll():
    global last_check
    root.after(100,poll)
    pet.tick(armed.is_set(),voice.speaking.is_set(),busy)
    if user.GetAsyncKeyState(0x42) & 0x8000 and user.GetAsyncKeyState(0x11) & 0x8000 and user.GetAsyncKeyState(0x12) & 0x8000:
        wake()
    try:
        while not events.empty():
            dispatch(*events.get_nowait())
        if armed.is_set() and time.monotonic()>deadline:
            armed.clear()
        if not armed.is_set() and status.get().startswith("Listening"):
            status.set("Ready • Say Hey Bablu")
        if time.monotonic()-last_check >= 1:
            last_check = time.monotonic()
            for key, due, task in agenda.pending():
                if due <= time.time() and key not in alerts:
                    alerts.add(key)
                    show()
                    pet.react("alarm")
                    root.bell()
                    log("Reminder  /  "+task,True)
                    messagebox.showinfo("Bablu • Reminder",task,parent=root)
                    pet.react("idle")
                    agenda.dismiss(key)
                    alerts.discard(key)
    except Exception as e:
        pet.react("error",3)
        show()
        log(e)


if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    home = Path(os.environ["LOCALAPPDATA"])/"MrBablu"
    home.mkdir(exist_ok=True)
    agenda = Agenda(home/"agenda.sqlite")
    root = tk.Tk()
    root.title("MR. BABLU")
    rect = wintypes.RECT()
    user.SystemParametersInfoW(48,0,ctypes.byref(rect),0)
    root.geometry(f"408x380+{max(0,rect.right-534)}+{max(0,rect.bottom-430)}")
    root.attributes("-topmost",True)
    bg = "#111629"
    root.configure(bg=bg,padx=16,pady=12)
    root.protocol("WM_DELETE_WINDOW",hide)
    status = tk.StringVar(value="Microphone off")
    audio = tk.BooleanVar(value=True)
    tk.Label(root,text="Bablu    •    Desktop assistant",fg="#73ead4",bg=bg,font=("Segoe UI",13,"bold")).pack(anchor="w")
    tk.Label(root,textvariable=status,fg="white",bg=bg).pack(anchor="w",pady=4)
    bar = tk.Frame(root,bg=bg)
    bar.pack(side="bottom",fill="x",pady=6)
    def button(label,fn):
        b = tk.Button(bar,text=label,command=fn,bg="#293451",fg="white",relief="flat")
        b.pack(side="left",padx=2)
        return b
    mic_button = button("Start mic",toggle_mic)
    camera_button = button("Camera off",toggle_camera)
    button("Hide",hide)
    button("Quit",root.destroy)
    tk.Checkbutton(bar,text="Speak",variable=audio,bg=bg,fg="white",selectcolor=bg).pack(side="left")
    line = tk.Frame(root,bg=bg)
    line.pack(side="bottom",fill="x",pady=6)
    entry = tk.Entry(line,font=("Segoe UI",12),relief="flat")
    entry.pack(side="left",fill="both",expand=True)
    def submit(*_):
        send("command",entry.get())
        entry.delete(0,"end")
    entry.bind("<Return>",submit)
    tk.Button(line,text=" Send ",command=submit,bg="#73ead4",relief="flat").pack(side="right")
    output = scrolledtext.ScrolledText(root,bg="#1d2540",fg="#edf3ff",font=("Segoe UI",11),wrap="word",relief="flat",padx=10,pady=10)
    output.pack(fill="both",expand=True)
    log("Ctrl + Alt + B  /  Bring me back\n\nTry “Open YouTube”, “Type hello”, “Fix my code” or “Remind me at 3 PM to study”.")
    pet = Companion(root,rect,send)
    last_check = deadline = 0
    if "--text" not in sys.argv:
        toggle_mic()
    if "--smoke" in sys.argv:
        root.after(2400,root.destroy)
    poll()
    try:
        root.mainloop()
    finally:
        pet.close()
