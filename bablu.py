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
from panel import Panel
from reply_bubble import ReplyBubble
from companion import Companion
from scout import Scout
from dashboard import Dashboard
import desktop_focus
import youtube_search
import youtube_box
import code_assist
import handsfree
import actions, brain, hands, voice
from reminders import Agenda, parse

user = ctypes.windll.user32
user.GetForegroundWindow.restype = ctypes.c_void_p
events = queue.Queue()
armed = threading.Event()
mic = camera = None
busy = False
youtube_request = None
paste_timer = None
review_box = None
target = None
alerts = set()
voice_only = False
standby = False
fallback = False
speech_engine = "Starting microphone"
panel = None
bubble = None
scout = None
visual_task = None
focus_request = None
typed = job_typed = False
hotkey_down = False
deadline = 0


def continuous():
    return voice_only and (panel is None or panel.options.get("continuous", True))


def listening_status():
    return "Listening - say a command" if armed.is_set() else "Ready - say Hey Bablu"


def setting(key,value):
    global mic, fallback, deadline
    if key == "text_replies" and not value and bubble:
        bubble.hide()
    if key == "scout" and scout:
        scout.set_enabled(value)
    if key == "continuous" and not value:
        deadline = time.monotonic() + (panel.options["delay"] if panel else 18)
    if key != "mic":
        return
    if mic:
        mic.set()
    armed.clear()
    if not value:
        status.set("Microphone off • Type a prompt")
        return
    fallback = False
    status.set("Starting microphone…")
    mic = threading.Event()
    start_listener(voice.listen)


def start_listener(fn):
    token = mic
    def forward(event,data):
        if not token.is_set():
            send("listener", (token, event, data))
    worker(fn,forward,token,armed)


approval = handsfree.Approval()


def ask_voice(prompt, callback):
    approval.request(callback)
    pet.react("review")
    if panel:
        log(prompt+". Confirm or cancel.")
        if not panel.options["speak"]:
            panel.open()
            return
    worker(voice.speak,prompt+". Say confirm or cancel.",result="prompted")


def send(event, data):
    events.put((event, data))


board = Dashboard(send)


def open_dashboard():
    try:
        url = board.start()
        board.publish(sys.modules[__name__],True)
        actions.open_chrome(url)
        root.withdraw()
    except OSError:
        log("Could not open Dashboard. Check Chrome and try again.")


def worker(fn, *args, result=None):
    if fn is voice.speak:
        args = (*args,voice.speech_ticket())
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
    if standby:
        pet.reveal()
        if scout:
            scout.reveal()
    if root.state() != "normal":
        target = user.GetForegroundWindow()
    if voice_only:
        return
    root.deiconify()
    root.lift()


def hide():
    armed.clear()
    if bubble:
        bubble.hide()
    root.withdraw()


def trace(event):
    if "--diagnose" in sys.argv and sys.stdout:
        print(event,flush=True)


def cue():
    import winsound
    try:
        winsound.Beep(880,110)
    except RuntimeError:
        winsound.MessageBeep()


def wake(beep=True):
    global deadline
    show()
    pet.react("idle")
    if not voice_only:
        entry.focus_set()
    if voice_only and beep and (not panel or panel.options["beep"]):
        worker(cue)
        trace("wake accepted")
    armed.set()
    deadline = time.monotonic()+(panel.options["delay"] if panel else 18)
    status.set("Listening…  •  Say a command" if mic else "Microphone off • Type a command")


def log(text, read=False):
    if voice_only:
        value = str(text)
        if value.startswith("You  /  "):
            board.record(value[8:],"Typed" if typed else "Voice")
        else:
            board.record(value)
        if panel:
            panel.log(text)
        if bubble and panel and panel.options.get("text_replies", True) and not str(text).startswith("You  /"):
            bubble.show(text)
        if read and (not panel or panel.options["speak"]):
            worker(voice.speak,str(text)[:600],result="spoken")
        return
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
    global busy, job_typed
    if busy:
        raise ValueError("A model is already working. Try again shortly.")
    job_typed = typed
    busy = {"patch":"coding","plan":"thinking"}.get(event,"scan" if fn is brain.screen else
            {"math":"math","code":"coding","complete":"coding","chat":"chat"}.get(args[0],"thinking"))
    log("Working locally…")
    worker(fn, *args, result=event)


def run_scout(point, perform, finished, failed):
    """Keep plain actions available if the visual helper is disabled."""
    if scout and scout.active:
        log("The UFO is working. Say cancel to stop, or wait for it to return.",True)
        return
    if scout and scout.enabled:
        if scout.start(point, perform, finished, failed):
            pet.react("working")
        return
    try:
        finished(perform(threading.Event()))
    except Exception as exc:
        failed(str(exc))


def search_youtube(topic):
    global youtube_request
    if youtube_request or (scout and scout.active):
        log("Please wait for the current search or say cancel.",True)
        return
    if not topic.isprintable() or len(topic)>240:
        log("Please use a shorter video title.",True)
        return
    youtube_request = youtube_box.SearchBox(topic)
    pet.react("thinking")
    log("Finding the YouTube search box.")
    worker(youtube_request.locate,result="youtube_box")


def fly_to_search(session,field):
    if not field or (scout and scout.active):
        session.close()
        log("I couldn't reach the YouTube search box. Check Chrome and try again.",True)
        return
    def perform(cancelled):
        def track(count):
            if scout and scout.enabled:
                scout.follow(field,count,session.topic,session.endpoint)
        track(0)
        session.submit(cancelled,track)
    def finished(_):
        pet.react("video",2)
        log("Searched YouTube for "+session.topic,True)
    def failed(reason):
        session.close()
        log(reason,True)
    if scout and scout.enabled:
        run_scout(scout.near(field.point),perform,finished,failed)
    else:
        # Keep the UI responsive and cancellation available without animation.
        global youtube_request
        youtube_request = session
        def submit_only():
            try:
                session.submit(session.cancelled,lambda count:None)
                return session,None
            except ValueError as exc:
                return session,str(exc)
        worker(submit_only,result="youtube_submitted")


def launch_task(name, reaction, message, url=None):
    if not url and name.startswith("youtube "):
        search_youtube(name[8:])
        return
    def perform(cancelled):
        if cancelled.is_set():
            raise RuntimeError("Action cancelled.")
        return actions.open_chrome(url) if url else actions.launch(name)
    def finished(_):
        pet.react(reaction,2.8)
        log(message,True)
    def failed(reason):
        pet.react("error",3)
        if "cancel" in reason.lower():
            log(reason,True)
        else:
            log("Chrome could not start. Check that Chrome opens normally from the Windows Start menu."
                if name in actions.CHROME_NAMES or name.split()[0] in actions.SITES else "Windows could not open that app or site.",True)
    point = scout.taskbar_target() if scout else None
    run_scout(point,perform,finished,failed)


def type_at(value, field):
    def perform(cancelled):
        if cancelled.is_set() or not field.matches(check_accessibility=True):
            raise ValueError("The focused text box changed or was cancelled. No text was entered.")
        track = (lambda count: scout.follow(field,count,value)) if scout and scout.enabled else None
        if track:
            track(0)
        handsfree.type_text(value,field.window,guard=field.matches,cancelled=cancelled,progress=track,
                            pace=.025 if scout and scout.enabled else 0)
    def finished(_):
        pet.react("done",2)
        log("Typing finished.",True)
    def failed(reason):
        pet.react("error",3)
        log(reason,True)
    point = scout.near(field.point) if scout else None
    run_scout(point,perform,finished,failed)


def prepare_type(value, expected, confirm=True):
    global focus_request
    if focus_request is not None or (scout and scout.active):
        log("A task is already running. Wait or say cancel.",True)
        return
    token = focus_request = object()
    pet.react("review")
    def find_field():
        try:
            return token,value,desktop_focus.capture(expected),None,confirm
        except Exception as exc:
            return token,value,None,str(exc),confirm
    worker(find_field,result="focus_target")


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
        if panel:
            prepare_type(text,hwnd,confirm=False)
        else:
            worker(actions.dictate, text, hwnd, result="pasted")
    paste_timer = root.after(3000, capture)


def command(text):
    global paste_timer, review_box, focus_request, visual_task, youtube_request
    if not continuous():
        armed.clear()
    text = text.strip()
    if not text:
        return
    foreground = desktop_focus.foreground() if voice_only else None
    show()
    if bubble:
        bubble.hide()
    log("You  /  "+text)
    clean = handsfree.normalize_command(text)
    if visual_task and visual_task.token is not None:
        if clean in ("cancel","stop","stop listening","go to sleep","quit bablu"):
            visual_task.cancel()
            if clean=="cancel":
                log("Visual action cancelled.")
                return
        else:
            log("Finish the current preview or say cancel.")
            return
    question = re.sub(r"^(?:hey bablu|bablu|chat)[, ]+", "",clean.replace("’","'"))
    if youtube_request is not None and question in ("cancel","stop","stop listening","sleep","go to sleep","take a nap"):
        if isinstance(youtube_request,youtube_box.SearchBox):
            youtube_request.close()
        youtube_request = None
        if question == "cancel":
            log("YouTube search cancelled.",True)
            return
    if question == "cancel" and focus_request is not None:
        focus_request = None
        pet.react("cancelled",2)
        log("Cancelled before typing.",True)
        return
    if question == "cancel" and scout and scout.active:
        scout.cancel()
        return
    if voice_only and question in ("stop listening","stop listening bablu","pause listening",
                                   "stop","go to sleep","sleep","take a nap"):
        if approval.action:
            approval.resolve("cancel")
        focus_request = None
        if scout and scout.active:
            scout.cancel()
        hide()
        if question in ("go to sleep","sleep","take a nap"):
            pet.react("sleeping")
            if standby:
                pet.conceal()
                if scout:
                    scout.conceal()
        else:
            pet.react("idle")
            log("Paused. Say Hey Bablu to wake me again.",True)
        return
    if focus_request is not None:
        log("Finding your focused text box. Wait or say cancel.",True)
        return
    if not approval.action and not review_box and not paste_timer:
        if voice_only and question in ("open dashboard","open bablu dashboard","show dashboard"):
            open_dashboard()
            return
        if question in ("what day is it","what is the date","what is today's date"):
            pet.react("clock",2)
            log(datetime.now().strftime("Today is %A, %B %d, %Y."),True)
            return
        if question in ("are you listening","are you working"):
            pet.react("happy",2)
            log("Bablu here. I'm listening." if armed.is_set() else "Bablu here. Say Hey Bablu to start listening." if mic and not mic.is_set() else "Bablu here. The microphone is off.",True)
            return
        if question in ("open edge","open microsoft edge","open msedge"):
            pet.react("cancelled",2)
            log("I only use Google Chrome. Say open Chrome to launch it.",True)
            return
        if voice_only and clean in ("speech status","microphone status"):
            if not mic or mic.is_set():
                log("The microphone is off.",True)
            elif speech_engine == "Windows speech ready":
                log("Windows speech is ready for preset commands. Run Repair-Bablu.cmd for Qwen dictation.",True)
            else:
                log(speech_engine,True)
            return
        operation = code_assist.intent(clean)
        if operation:
            if busy:
                log("Please wait for the current request to finish.",True)
                return
            path = code_assist.active_file(foreground) if not typed else None
            if not path:
                choice = filedialog.askopenfilename(parent=root,title="Select the saved source file to "+operation,
                    initialdir=str(code_assist.selected.parent) if code_assist.selected else None,
                    filetypes=[("Python and JavaScript","*.py *.js *.mjs *.cjs")])
                if not choice:
                    log("No file selected.")
                    return
                path = code_assist.selected = Path(choice)
            def work():
                try:
                    if operation=="check":
                        return "report",code_assist.check(path)
                    return code_assist.repair(path,text)
                except Exception as exc:
                    return "error",str(exc)[:350]
            job("code_result",work,"code")
            return
        if voice_only and clean=="vision status":
            import visual
            worker(visual.status,result="vision_status")
            return
        match = re.fullmatch(r"(?:(showui|tars) )?(click|drag) (.+)",clean)
        if voice_only and match and scout:
            if scout.active or busy:
                log("Wait for the current task to finish.")
                return
            from visual_task import VisualTask
            provider,kind,instruction = match.groups()
            provider = provider or ("tars" if kind=="drag" else "showui")
            def launch(point,perform):
                run_scout(scout.near(point),perform,lambda _:log("Mouse action completed."),log)
            visual_task = VisualTask(root,launch,log)
            root.withdraw()
            visual_task.start(provider,kind,instruction)
            if bubble:
                root.after(2500,bubble.hide)
            return
        if question in ("show ufo","test ufo","ufo demo"):
            if not scout or not scout.enabled:
                log("Enable the animated UFO helper in Settings first.",True)
                return
            point = scout.clamp((scout.rect.right*.45,scout.rect.bottom*.42))
            def demo_finished(_):
                pet.react("happy",1.4)
                log("UFO is ready.",True)
            run_scout(point,lambda cancelled:None,demo_finished,lambda reason:log(reason,True))
            return
        if question in ("who are you","what is your name","whats your name","what's your name",
                        "tell me your name","your name","name","may i know your name","what should i call you"):
            pet.react("happy",2)
            log("My name is Bablu. I'm your desktop assistant.",True)
            return
        if question in ("hi","hello","hey","how are you","are you listening","are you working"):
            pet.react("happy",2)
            log("Hi, I'm Bablu. I'm listening.",True)
            return
        if question in ("what can you do","help"):
            log("I can open apps, set reminders and type for you. Try open Chrome or list reminders.",True)
            return
        if question in ("which model are you using","model status","models"):
            job("answer",brain.model_status,"status")
            return
    if voice_only:
        clean = handsfree.normalize(clean)
        if approval.action:
            if clean not in ("confirm","cancel"):
                log("Please say confirm or cancel for the pending action.")
                return
            if not approval.resolve(clean):
                pet.react("cancelled",2)
                log("Cancelled.",True)
            return
        if clean in ("quit bablu","exit bablu"):
            root.destroy()
            return
        if clean == "what time is it":
            pet.react("clock",2)
            log("It is "+datetime.now().strftime("%I:%M %p")+".",True)
            return
        if clean == "help":
            log("Try open YouTube, open calculator, type hello, list reminders, or remind me in ten seconds to drink water.",True)
            return
        if not typed and clean.startswith("type "):
            match = re.search(r"\btype\s+(.+)",text,re.I)
            value = match.group(1).strip() if match else clean[5:]
            if len(value)>240 or not value.isprintable():
                log("Please dictate a short single line.",True)
                return
            prepare_type(value,foreground)
            return
        if clean.startswith("remind me"):
            text = clean
        if not typed and re.search(r"\b(?:read|describe|scan|analyze|analyse|look at|what.s on|what is on|explain|understand) (?:my |the )?screen\b",clean) and not clean.startswith(("search ","remind me ")):
            ask_voice("Capture your primary screen for local analysis",lambda:job("answer",brain.screen,text))
            return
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
        if standby:
            pet.conceal()
    elif clean in ("hide","cancel","hide bablu"):
        hide()
        if standby and clean!="cancel":
            pet.conceal()
            if scout:
                scout.conceal()
    elif clean in ("reminders","list reminders","show reminders"):
        pet.react("clock",3)
        log("\n".join(datetime.fromtimestamp(t).strftime("%a %I:%M %p")+"  "+s
                      for _,t,s in agenda.pending()) or "No reminders scheduled.",True)
    elif clean.startswith("remind me"):
        when, task = parse(text)
        agenda.add(when, task)
        pet.react("clock",3)
        log(when.strftime("Reminder set for %a %d %b, %I:%M %p — ")+task, True)
    elif clean.startswith("play first youtube video for "):
        topic = clean.removeprefix("play first youtube video for ")
        if youtube_request:
            log("Please wait for the current search or say cancel.",True)
            return
        youtube_request = object()
        log("Finding the first YouTube video for "+topic)
        worker(youtube_search.resolve,youtube_request,topic,result="youtube_result")
    elif clean.startswith(("search google for ","search youtube for ","search chrome for ","search for ")):
        query = clean.split(" for ",1)[1].strip()
        if not query:
            log("What should I search for?",True)
            return
        site = "youtube" if clean.startswith("search youtube") else "chrome search" if clean.startswith("search chrome") else "google"
        if site=="youtube":
            original = re.search(re.escape(query),text,re.I)
            if original:
                query = original[0]
        launch_task(site+" "+query,"video" if site=="youtube" else "browse",
                    "Opening search results for "+query)
    elif clean.startswith("open "):
        destination = clean[5:].removesuffix(" in chrome")
        app = "chrome" if destination in actions.CHROME_NAMES else destination.split()[0]
        label = {"chrome":"Google Chrome","youtube":"YouTube","github":"GitHub","gmail":"Gmail"}.get(app,app.title())
        message = "Opening "+label+(" in Chrome." if app in actions.SITES else ".")
        launch_task(destination,{"youtube":"video","gmail":"mail","github":"coding","calculator":"math",
                               "notepad":"typing"}.get(app,"browse"),message)
    elif clean.startswith("type "):
        value = text[5:]
        review("Paste in 3 seconds", "After approval, click the destination field within 3 seconds. "
               "Text will be entered in the active window.\n\n"+value, lambda: paste(value))
    elif re.search(r"\b(?:read|describe|scan|analyze|analyse|look at|what.s on|what is on|explain|understand) (?:my |the )?screen\b",clean):
        if messagebox.askyesno("Screen access","Capture your primary display for local analysis?"):
            hide()
            pet.react("scan",2)
            root.after(400,lambda origin=typed: send("typed_capture" if origin else "capture",text))
        else:
            pet.react("cancelled",1.5)
    elif clean.split(" ")[0] in ("chat","math","complete","code","calculate"):
        kind = clean.split(" ")[0]
        job("answer",brain.ask,"math" if kind=="calculate" else kind,text)
    else:
        quick = brain.natural_request(clean)
        if quick:
            handle("quick_plan",quick)
        else:
            job("plan",brain.plan,text)


def dispatch(event, data):
    global typed
    previous = typed
    typed = event in ("typed","typed_capture") or (job_typed and event in ("plan","patch","answer","failed","code_result"))
    try:
        handle(event,data)
    finally:
        typed = previous


panel_timer = None


def open_pet_panel():
    global panel_timer
    panel_timer = None
    if panel:
        if bubble:
            bubble.hide()
        panel.open()
    else:
        show()


def pet_tap(action):
    global panel_timer
    if panel_timer is not None:
        root.after_cancel(panel_timer)
        panel_timer = None
    if action == "silence":
        voice.stop_speech()
    elif voice.speaking.is_set():
        panel_timer = root.after(max(500,user.GetDoubleClickTime())+60,open_pet_panel)
    else:
        open_pet_panel()


def handle(event, data):
    global busy, mic, fallback, focus_request, speech_engine, youtube_request
    if event in ("plan","patch","answer","failed","code_result"):
        busy = False
    if event == "listener":
        # Home can stop or replace the listener while its events are queued.
        token, kind, payload = data
        if token is mic and not token.is_set():
            dispatch(kind, payload)
        return
    if event == "home":
        if armed.is_set() and mic and not mic.is_set() and panel.options["mic"]:
            panel.vars["mic"].set(False)
            panel.save("mic", False)
            return
        if not panel.options["mic"]:
            panel.vars["mic"].set(True)
            panel.save("mic", True)
        elif not mic or mic.is_set():
            setting("mic", True)
        wake()
        return
    if event == "dashboard":
        board.apply(sys.modules[__name__],data)
        return
    if event == "spoken":
        trace("speech playback complete")
        if voice_only and mic and not mic.is_set():
            status.set(listening_status())
        return
    if event == "prompted":
        if approval.action:
            approval.deadline = time.monotonic()+18
            wake(beep=False)
        return
    if event == "pet":
        if data == "fallback":
            pet.fallback()
        elif data in ("panel","silence"):
            pet_tap(data)
        elif data == "restart" and voice_only:
            request_restart()
        elif data == "quit":
            root.destroy()
        elif data == "wake":
            wake()
        else:
            command(data)
    elif event == "status":
        speech_engine = data
        status.set(listening_status() if armed.is_set() and ("ready" in data.lower()) else data)
        if voice_only and sys.stdout:
            print(data,flush=True)
    elif event == "unclear":
        if armed.is_set() and not voice.speech_blocked():
            pet.react("error",1)
            log("I missed that. Try a short command like Open Chrome.")
    elif event == "offline":
        if voice_only:
            if not fallback:
                fallback = True
                start_listener(handsfree.listen)
            else:
                pet.react("error")
                log("Microphone unavailable. Check Windows speech permissions.",True)
            return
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
    elif event in ("command","typed"):
        trace("command received")
        command(data)
        trace("command dispatched")
    elif event == "youtube_box":
        session,field = data
        if session is youtube_request:
            youtube_request = None
            fly_to_search(session,field)
        else:
            session.close()
    elif event == "youtube_submitted":
        session,error = data
        if session is youtube_request:
            youtube_request = None
            log(error or "Searched YouTube for "+session.topic,True)
    elif event == "youtube_result":
        token,url,message = data
        if token is youtube_request:
            youtube_request = None
            launch_task("youtube","video",message,url)
    elif event == "vision_status":
        log(data)
    elif event == "focus_target":
        token,value,field,error,confirm = data
        if token is not focus_request:
            return
        focus_request = None
        if error:
            pet.react("error",3)
            log(error,True)
        elif confirm:
            ask_voice("Type into the selected text box. "+value,lambda:type_at(value,field))
        else:
            type_at(value,field)
    elif event in ("capture","typed_capture"):
        job("answer",brain.screen,data)
    elif event == "code_result":
        outcome,result=data
        if outcome=="review":
            path,original,updated,diff=result
            def apply_review():
                backup=actions.apply(path,original,updated)
                pet.react("done",2)
                log("Saved "+path.name+". Backup: "+backup.name,True)
            review("Apply checked edit",str(path)+"\n\n"+diff,apply_review)
        else:
            pet.react("error" if outcome=="error" else "done",2)
            log(result,True)
    elif event == "patch":
        path, raw, new, diff = data
        def save():
            backup = actions.apply(path,raw,new)
            pet.react("done",2.5)
            log("Backup: "+str(backup))
        if voice_only and not typed:
            if len(diff)>400:
                log("This change is too long to review by voice. No file was changed.",True)
            else:
                ask_voice("Apply changes to "+path.name+". "+diff.replace("+"," plus ").replace("-"," minus "),save)
            return
        review("Apply repair",str(path)+"\n\n"+diff,save)
    elif event == "pasted":
        pet.react("done",2)
        log("Typing finished.")
    elif event in ("plan","quick_plan"):
        action, value = data
        if action == "reply":
            log(value,True)
        elif action in ("google","youtube"):
            prompt = "Search "+action.title()+" for "+value
            def search():
                launch_task(action+" "+value,"video" if action=="youtube" else "browse","Searching "+action.title()+" for "+value)
            if voice_only and not typed:
                ask_voice(prompt,search)
            elif messagebox.askyesno("Confirm search",prompt+"?"):
                search()
        elif action == "math":
            job("answer",brain.ask,"math",value)
        elif action == "remind":
            if voice_only and not typed:
                ask_voice(value,lambda:command(value))
            elif parse(value) and messagebox.askyesno("Schedule reminder?",value):
                command(value)
        elif voice_only and not typed and action=="open":
            ask_voice("Open "+value,lambda:command("open "+value))
        elif action == "type" or messagebox.askyesno("Open application?",value):
            command(action+" "+value)
    else:
        show()
        pet.react("happy" if event=="answer" else "error",2.1)
        if voice_only and event in ("error","failed"):
            if panel and event=="error":
                log("Action unavailable. Check your settings.")
            if event=="failed":
                log("I could not finish that task. Check the local model or try again.",True)
            return
        log(data,event=="answer")


restarting = False


def request_restart():
    global restarting
    if restarting:
        return
    restarting = True
    root.quit()


def poll():
    global last_check, hotkey_down
    root.after(50,poll)
    activity = "scout_"+scout.state if scout and scout.active else busy
    pet.tick(armed.is_set() and not activity,voice.speaking.is_set(),activity)
    pressed = bool(user.GetAsyncKeyState(0x42) & 0x8000 and user.GetAsyncKeyState(0x11) & 0x8000 and user.GetAsyncKeyState(0x12) & 0x8000)
    if pressed and not hotkey_down:
        wake()
    hotkey_down = pressed
    try:
        while not events.empty():
            dispatch(*events.get_nowait())
            if restarting:
                return
        if approval.action and time.monotonic()>approval.deadline:
            approval.resolve("cancel")
            pet.react("cancelled",1)
        if armed.is_set() and not continuous() and time.monotonic()>deadline:
            armed.clear()
        if not armed.is_set() and status.get().startswith("Listening"):
            status.set("Ready • Say Hey Bablu")
        if voice_only and board.server:
            board.publish(sys.modules[__name__])
        if time.monotonic()-last_check >= 1:
            last_check = time.monotonic()
            for key, due, task in agenda.pending():
                if due <= time.time() and key not in alerts:
                    alerts.add(key)
                    show()
                    pet.react("alarm")
                    root.bell()
                    log("Reminder  /  "+task,True)
                    if voice_only:
                        root.after(4500,lambda:pet.react("idle"))
                        agenda.dismiss(key)
                        alerts.discard(key)
                        continue
                    messagebox.showinfo("Bablu • Reminder",task,parent=root)
                    pet.react("idle")
                    agenda.dismiss(key)
                    alerts.discard(key)
    except Exception as e:
        trace(type(e).__name__)
        pet.react("error",3)
        show()
        log("I could not do that. Please try again." if voice_only else e,voice_only)


if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    home = Path(os.environ["LOCALAPPDATA"])/"MrBablu"
    home.mkdir(exist_ok=True)
    agenda = Agenda(home/"agenda.sqlite")
    # Match UI Automation's physical screen coordinates on scaled Windows desktops.
    user.SetProcessDPIAware()
    root = tk.Tk()
    voice_only = "--text" not in sys.argv
    standby = voice_only and ("--standby" in sys.argv or "--hidden" in sys.argv)
    if voice_only:
        root.withdraw()
    root.title("MR. BABLU")
    rect = wintypes.RECT()
    user.SystemParametersInfoW(48,0,ctypes.byref(rect),0)
    root.geometry(f"408x380+{max(0,rect.right-534)}+{max(0,rect.bottom-430)}")
    root.attributes("-topmost",True)
    if voice_only:
        status = tk.StringVar()
        panel = Panel(root,rect,home/"settings.json",lambda text:send("typed",text),setting,status,request_restart,open_dashboard,board.history.clear)
        pet = Companion(root,rect,send,standby=standby)
        if standby and "--hidden" not in sys.argv:
            pet.reveal()
        bubble = ReplyBubble(root,rect,panel.open)
        scout = Scout(root,rect,enabled=panel.options["scout"],visible=not standby)
        last_check = deadline = 0
        mic = threading.Event()
        import restart_tray
        home_key = None if "--smoke" in sys.argv else lambda: send("home", None)
        tray = restart_tray.RestartIcon(root, lambda: send("pet", "restart"), home_key)
        if home_key and not tray.home:
            trace("Windows did not reserve Home. Enable the mic in Settings and use Ctrl+Alt+B.")
        if "--smoke" in sys.argv:
            root.update()
            if standby:
                assert not root.winfo_viewable()
                if "--hidden" in sys.argv:
                    assert pet.native is None
                else:
                    assert pet.native and pet.native.win.winfo_viewable()
            root.after(1200,root.destroy)
        else:
            setting("mic",panel.options["mic"])
            if not panel.options["mic"]:
                pet.reveal()
        poll()
        try:
            root.mainloop()
        finally:
            mic.set()
            if isinstance(youtube_request,youtube_box.SearchBox):
                youtube_request.close()
            voice.stop_speech()
            board.close()
            agenda.db.close()
            scout.close()
            pet.close()
        if restarting:
            root.destroy()
            restart_tray.relaunch(__file__, sys.argv[1:])
        sys.exit()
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
