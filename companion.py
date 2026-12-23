import json
import math
import os
import re
import subprocess
import threading
import time
import tkinter as tk
from pathlib import Path


REACTIONS = json.loads(Path(__file__).with_name("reactions.js").read_text().split("=",1)[1].strip().rstrip(";"))


class Companion:
    def __init__(self, root, rect, send, standby=False):
        self.root, self.rect, self.send = root, rect, send
        self.state = "idle"
        self.until = 0
        self.rest = "idle"
        self.process = None
        self.native = None
        self.ready = False
        if standby:
            return
        for base in (Path("."), Path(r"D:\BABLU-model\bubblu")):
            exe = base.resolve()/"node_modules/electron/dist/electron.exe"
            if exe.exists() and not os.getenv("BABLU_NATIVE"):
                try:
                    self.process = subprocess.Popen([str(exe),str(Path("pet.cjs").resolve())],
                        stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,creationflags=0x08000000)
                    threading.Thread(target=self.read,daemon=True).start()
                    root.after(5000,self.check)
                    return
                except OSError:
                    continue
        self.fallback()

    def reveal(self):
        if self.native is None and self.process is None:
            self.fallback()

    def conceal(self):
        if self.native:
            self.native.win.destroy()
            self.native = None
        self.react("idle")
        self.state = "idle"

    def read(self):
        for line in self.process.stdout:
            key = line.strip()
            if key.startswith("pose:"):
                self.ready = True
            if key in ("panel","silence","wake","restart","quit","sleep","hide"):
                self.send("pet",key)
        self.send("pet","fallback")

    def check(self):
        if not self.ready:
            self.close()
            self.fallback()

    def close(self):
        if self.process and self.process.poll() is None:
            try:
                self.process.stdin.write("quit\n")
                self.process.stdin.flush()
            except OSError:
                pass

    def fallback(self):
        if self.native:
            return
        try:
            import pymupdf
        except ImportError:
            self.send("error","Pet unavailable. Install pymupdf or Electron.")
            return
        self.native = Native(self.root,self.rect,self.send,self)

    def react(self, name, seconds=0):
        self.rest = name
        self.until = time.monotonic()+seconds if seconds else 0

    def tick(self, listening, speaking, busy):
        if self.until and time.monotonic() >= self.until:
            self.react("idle")
        state = ("speaking" if speaking else "listening" if listening else
                 busy if busy else self.rest)
        if not speaking and not busy and (self.until or self.rest in REACTIONS):
            state = self.rest
        if busy in ("scout_outbound","scout_working","scout_returning"):
            state = busy
        if state == self.state:
            return
        self.state = state
        if not self.native and self.process:
            try:
                self.process.stdin.write(state+"\n")
                self.process.stdin.flush()
            except OSError:
                self.fallback()


class Native:
    def __init__(self,root,rect,send,host):
        self.host = host
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)
        self.win.attributes("-topmost",True,"-transparentcolor","#010203")
        self.win.geometry(f"96x108+{rect.right-102}+{rect.bottom-108}")
        self.label = tk.Label(self.win,bg="#010203",bd=0,cursor="hand2")
        self.label.pack(fill="both",expand=True)
        self.label.bind("<Button-1>",lambda e:send("pet","panel"))
        self.label.bind("<Double-Button-1>",lambda e:send("pet","silence"))
        menu = tk.Menu(self.win,tearoff=False)
        for name in ("Wake","Hide","Sleep","Restart","Quit"):
            menu.add_command(label=name,command=lambda n=name:send("pet",n.lower()))
        self.label.bind("<Button-3>",lambda e:menu.tk_popup(e.x_root,e.y_root))
        source = Path("pet.html").read_text(encoding="utf8")
        self.svg = source[source.index("<svg"):source.index("</svg>")+6]
        for key,color in dict(fur="#f8dbac",dark="#614a40",coffee="#884f30").items():
            self.svg = self.svg.replace("url(#"+key+")",color)
        self.clips = json.loads(Path("motion.js").read_text().split("=",1)[1].strip().rstrip(";"))
        self.pose = [5,0,1,0,0]
        self.state = ""
        self.draw()

    def draw(self):
        import pymupdf
        now = time.monotonic()
        if self.state != self.host.state:
            self.state = self.host.state
            self.start = now
            self.previous = self.pose
        reaction = REACTIONS.get(self.state)
        mode_name = reaction[0] if reaction else self.state
        duration, frames = self.clips[mode_name]
        t = now-self.start
        blend = min(t/.36,1)
        blend = blend*blend*(3-2*blend)
        phase = (t/duration%1)*60
        index = int(phase)
        frame = [a+(b-a)*(phase-index) for a,b in zip(frames[index],frames[index+1])]
        self.pose = [a+(b-a)*blend for a,b in zip(self.previous,frame)]
        angle,y,jaw,bounce,ear = self.pose
        s = self.svg
        if reaction:
            _, color, path = reaction
            wave = math.sin(t/.18)
            rotation = wave*22 if self.state=="alarm" else 0
            s = s.replace('translate(168 34)" opacity="0"',f'translate(168 {34+4*wave}) rotate({rotation})"')
            s = s.replace("#242945",color)
            fill = "white" if self.state=="video" else "none"
            s = s.replace('id="glyph" d="M0 0" fill="none"',f'id="glyph" d="{path}" fill="{fill}"')
        else:
            s = s.split('<g id="badge"')[0]+"</svg>"
        piloting = mode_name.startswith("scout_")
        for key,mode in dict(pc="working",dots="thinking",heart="happy",sound="listening").items():
            if mode != self.state and not (mode=='working' and (mode_name=='working' or piloting)):
                s = re.sub(fr'<g id="{key}".*?</g>|<path id="{key}".*?/>',"",s,flags=re.S)
        if piloting:
            # Use the same clock across takeoff, work and return so taps never reset.
            tap = 6*math.sin(now*16)
            s = s.replace('class="iris"', 'class="iris" transform="translate(0 3)"')
            s = s.replace('id="leftPaw"', f'id="leftPaw" transform="translate(0 {tap})"')
            s = s.replace('id="rightPaw" href="#controlPaw" transform="translate(200 0)',
                          f'id="rightPaw" href="#controlPaw" transform="translate(200 {-tap})')
            s = s.replace('id="signal"', f'id="signal" opacity="{.65+.35*math.sin(now*7)}"')
            s = re.sub(r'<path id="bar".*?/>',"",s)
        else:
            s = re.sub(r'<g id="pilot".*?</g>',"",s,flags=re.S)
        if mode_name == "sleeping":
            s = re.sub(r'<g class="eye">.*?</g></g>',"",s,flags=re.S)
        else:
            blink = min(1, .08+abs(now%4.8-.1)*10)
            s = s.replace('class="eye"',f'class="eye" transform="translate(0 94) scale(1 {blink}) translate(0 -94)"')
        for key,transform in dict(head=f"translate(0 {y}) rotate({angle} 100 140)",
                                  pet=f"translate(0 {bounce})",
                                  side=f"rotate({ear} 50 55)",
                                  jaw=f"translate(0 122) scale(1 {jaw}) translate(0 -122)").items():
            s = s.replace(f'id="{key}"',f'id="{key}" transform="{transform}"')
        with pymupdf.open(stream=s.encode(),filetype="svg") as doc:
            pix = doc[0].get_pixmap(matrix=pymupdf.Matrix(.415,.415),alpha=True)
            self.photo = tk.PhotoImage(data=pix.tobytes("png"))
        self.label.configure(image=self.photo)
        self.win.after(50 if self.state in ("idle","sleeping") else 33,self.draw)
