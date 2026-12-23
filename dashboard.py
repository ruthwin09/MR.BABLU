"""Local browser UI. Only the desktop event loop can change assistant state."""
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import threading
import time

ROOT = Path(__file__).resolve().parent
ASSETS = {"/": ("web/index.html", "text/html"), "/app.css": ("web/app.css", "text/css"),
          "/app.js": ("web/app.js", "text/javascript"), "/sky.svg": ("web/sky.svg", "image/svg+xml"),
          "/scout.png": ("assets/ufo/frame_02.png", "image/png")}


def page():
    svg = (ROOT/"pet.html").read_text(encoding="utf8").split("<svg ",1)[1].split("</svg>",1)[0]
    pet = '<svg class="pet" aria-hidden="true" viewBox="0 0 200 260">' + svg[svg.index("<defs>"):] + "</svg>"
    return (ROOT/"web/index.html").read_text(encoding="utf8").replace("<!--PET-->",pet)


def valid(data):
    if not isinstance(data,dict):
        return False
    key, val = data.get("action"),data.get("value")
    if key == "command":
        return isinstance(val,str) and 0 < len(val.strip()) <= 2000 and val.isprintable()
    if key == "setting":
        from panel import DEFAULTS
        name = data.get("name")
        return (isinstance(name,str) and name in DEFAULTS and type(val) is type(DEFAULTS[name])
                and (name != "delay" or 5 <= val <= 45))
    if key == "remind":
        try:
            return (isinstance(val,str) and 0 < len(val.strip()) <= 240 and val.isprintable()
                    and datetime.fromisoformat(data["when"]) > datetime.now())
        except (KeyError,ValueError,TypeError):
            return False
    if key == "dismiss":
        return type(val) is int and 0 < val < 2**63 and type(data.get("due")) in (float,int)
    return key in ("wake","restart","clear","models","panel","silence")


class Handler(BaseHTTPRequestHandler):
    timeout = 6

    def log_message(self,*args):
        pass

    def reply(self, code, data=b"", mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def authorized(self):
        board = self.server.board
        return (self.headers.get("Host") == board.host and
                secrets.compare_digest(self.headers.get("Authorization","").encode(),("Bearer "+board.key).encode()))

    def do_GET(self):
        board = self.server.board
        if self.headers.get("Host") != board.host:
            return self.reply(403)
        if self.path == "/state":
            if not self.authorized():
                return self.reply(403)
            return self.reply(200,board.snapshot)
        if self.path not in ASSETS:
            return self.reply(404)
        name,mime = ASSETS[self.path]
        self.reply(200,page().encode() if self.path=="/" else (ROOT/name).read_bytes(),mime)

    def do_POST(self):
        board = self.server.board
        if (self.path != "/action" or not self.authorized() or
            self.headers.get("Origin") != "http://"+board.host or
            self.headers.get_content_type() != "application/json"):
            return self.reply(403)
        try:
            length = int(self.headers.get("Content-Length","0"))
            if not 0 < length <= 16384:
                return self.reply(413)
            data = json.loads(self.rfile.read(length))
            if not valid(data):
                return self.reply(400)
        except (ValueError,RecursionError):
            return self.reply(400)
        board.send("dashboard",data)
        self.reply(202,b"{}")


class Dashboard:
    def __init__(self,send):
        self.send = send
        self.key = secrets.token_urlsafe(32)
        self.server = None
        self.history = deque(maxlen=100)
        self.started = time.time()
        self.snapshot = b"{}"
        self.models = None
        self.checking = False
        self.last = 0
        self.count = 0

    def record(self,text,source="Bablu"):
        self.count += 1
        self.history.append(dict(id=self.count,at=time.time(),source=source,text=str(text)[:6000]))

    def start(self):
        if self.server is None:
            self.server = ThreadingHTTPServer(("127.0.0.1",0),Handler)
            self.server.board = self
            self.host = "127.0.0.1:"+str(self.server.server_port)
            threading.Thread(target=self.server.serve_forever,daemon=True).start()
        return "http://"+self.host+"/#"+self.key

    def close(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def check_models(self):
        if self.checking:
            return
        self.checking = True
        def check():
            try:
                import brain, visual, local_chat
                try:
                    available = [m["name"] for m in brain.request("tags")["models"]]
                except (OSError,KeyError,ValueError,TypeError):
                    available = None
                cache = local_chat.snapshot()
                self.models = dict(ollama=available,cache=cache.parent.parent.name.split("--")[-1] if cache else None,
                                   vision=visual.status().splitlines(),at=time.time())
            except Exception:
                self.models = {"error":"Unable to check local models."}
            finally:
                self.checking = False
        threading.Thread(target=check,daemon=True).start()

    def publish(self,app,force=False):
        if not self.server or (not force and time.monotonic()-self.last < .35):
            return
        self.last = time.monotonic()
        scout = app.scout
        options = app.panel.options
        self.snapshot = json.dumps(dict(started=self.started,history=list(self.history),
            reminders=app.agenda.pending(),options=options,pose=app.pet.state,
            scout=scout.state,screen=[scout.rect.right,scout.rect.bottom],position=[round(v) for v in scout.position],
            work=str(app.busy or ""),listening=app.armed.is_set(),
            speaking=app.voice.speaking.is_set(),speech=app.speech_engine,
            pending=bool(app.approval.action),models=self.models,checking=self.checking,
            reviewing=bool(app.review_box or app.paste_timer or (app.visual_task and app.visual_task.token))
        )).encode()

    def apply(self,app,data):
        key,val = data["action"],data.get("value")
        if key == "command":
            app.dispatch("typed",val.strip())
        elif key == "setting":
            name = data["name"]
            (app.panel.delay if name=="delay" else app.panel.vars[name]).set(val)
            app.panel.save(name,val)
            label = {"mic":"Microphone","beep":"Wake sound","speak":"Spoken replies",
                     "text_replies":"Text replies","continuous":"Continuous listening",
                     "dismiss":"Auto-hide panel","scout":"Scout","delay":"Timeout"}[name]
            self.record(label+(" set to "+str(val)+"s" if name=="delay" else " enabled" if val else " disabled"),"Settings")
        elif key == "silence":
            app.pet_tap("silence")
        elif key == "wake":
            app.wake()
            self.record("Wake requested","Controls")
        elif key == "clear":
            app.panel.clear()
            self.history.clear()
        elif key == "panel":
            app.panel.open()
        elif key == "restart":
            app.request_restart()
        elif key == "models":
            self.check_models()
        elif key == "remind":
            when = datetime.fromisoformat(data["when"])
            if when > datetime.now():
                app.agenda.add(when,val.strip())
                self.record("Reminder set for "+when.strftime("%d %b, %I:%M %p")+" — "+val,"Reminders")
            else:
                self.record("Choose a future reminder time.","Reminders")
        elif key == "dismiss":
            for task_id,due,task in app.agenda.pending():
                if (task_id,due)==(val,data["due"]):
                    app.agenda.dismiss(task_id)
                    self.record("Removed reminder — "+task,"Reminders")
                    break
        self.publish(app,True)
