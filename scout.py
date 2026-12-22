"""Blender-rendered, click-through UFO with an action-synchronized flight."""
import math
import desktop_focus
import queue
import threading
import time
import tkinter as tk
from pathlib import Path

from overlay import nonactivating

WIDTH, HEIGHT = 51, 39
ASSETS = Path(__file__).with_name("assets")/"ufo"


def flight_point(start, end, progress):
    """Smoothstep acceleration, with a shallow arc and zero velocity at ends."""
    t = max(0., min(1., progress))
    easing = t*t*(3-2*t)
    distance = math.dist(start, end)
    arc = min(58, distance*.11)*math.sin(math.pi*t)**2
    return (start[0]+(end[0]-start[0])*easing,
            start[1]+(end[1]-start[1])*easing-arc)


def flight_duration(start, end):
    return max(.38, min(1.6, math.dist(start,end)/820+.30))


class Scout:
    def __init__(self, root, rect, enabled=True, visible=True):
        self.root, self.rect = root, rect
        self.enabled, self.visible = enabled, visible
        self.win = self.label = None
        self.frames = []
        self.position = self.dock()
        self.state = "idle"
        self.timer = None
        self.closed = False
        self.results = queue.Queue()
        self.mission = None
        self.tracking = None

    @property
    def active(self):
        return self.state != "idle"

    def dock(self):
        return (self.rect.right-102-WIDTH-8, self.rect.bottom-HEIGHT-4)

    def taskbar_target(self):
        return self.clamp(((getattr(self.rect,"left",0)+self.rect.right)//2-WIDTH//2,
                           self.rect.bottom-HEIGHT-24))

    def near(self, point):
        """Park beside/above an editable field, without obscuring the caret."""
        x,y = point
        return self.clamp((x-WIDTH/2, y-HEIGHT-18 if y > HEIGHT+24 else y+20))

    def clamp(self, point):
        return (max(getattr(self.rect,"left",0), min(point[0], self.rect.right-WIDTH)),
                max(getattr(self.rect,"top",0), min(point[1], self.rect.bottom-HEIGHT)))

    def set_enabled(self, value):
        self.enabled = bool(value)
        if not self.enabled and self.win:
            self.win.withdraw()
        self._schedule()

    def reveal(self):
        self.visible = True
        self._schedule()

    def conceal(self):
        self.visible = False
        if self.win:
            self.win.withdraw()

    def _build(self):
        self.win = tk.Toplevel(self.root)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.attributes("-topmost",True,"-transparentcolor","#010203")
        self.win.configure(bg="#010203", takefocus=False)
        self.label = tk.Canvas(self.win,bg="#010203",bd=0,highlightthickness=0,takefocus=False)
        self.label.pack(fill="both",expand=True)
        self.frames = [tk.PhotoImage(file=str(p)).subsample(3,3)
                       for p in sorted(ASSETS.glob("frame_*.png"))]
        if not self.frames:
            self.win.destroy()
            self.win = None
            self.enabled = False
            return
        nonactivating(self.win, click_through=True)

    def follow(self, field, count):
        # Called by the typing worker. Only the UI thread touches Tk.
        self.tracking = (field,count)

    def _target(self):
        if self.state != "working" or not self.tracking:
            return None
        field,count = self.tracking
        try:
            info = desktop_focus.gui_info(field.window)
            if info.hwndFocus != field.focus:
                return None
            point = desktop_focus.caret_point(info)
        except (OSError,RuntimeError):
            point = None
        if point is None:
            # Custom editors may expose only a field rectangle.
            x,y = field.point
            x += count*7
            if field.bounds:
                left,top,width,height = field.bounds
                x = min(x,round(left+width-3))
            point = (x,y)
        x,y = point
        return (max(getattr(self.rect,"left",0),min(x,self.rect.right-4)),
                max(getattr(self.rect,"top",0),min(y,self.rect.bottom-4)))

    def _render(self, now):
        if not self.enabled or not self.visible or not self.active:
            return
        if self.win is None:
            self._build()
        if not self.win:
            return
        point = self._target()
        if point:
            self.position = self.near(point)
        x,y = map(round,self.clamp(self.position))
        top = min(y,point[1]-3) if point else y
        bottom = max(y+HEIGHT,point[1]+4) if point else y+HEIGHT
        self.win.geometry(f"{WIDTH}x{bottom-top}+{x}+{top}")
        canvas = self.label
        canvas.delete("all")
        if point:
            tx,ty = point[0]-x,point[1]-top
            cx,cy = WIDTH//2,y-top+HEIGHT//2
            pulse = 2+math.sin(now*22)
            for width,color in ((8,"#087b99"),(4,"#22dfff"),(1,"#eaffff")):
                canvas.create_polygon(cx-width,cy,cx+width,cy,tx+1,ty,tx-1,ty,
                                      fill=color,tags="beam")
            canvas.create_oval(tx-pulse,ty-pulse,tx+pulse,ty+pulse,
                               fill="#ffffff",outline="#24efff",tags="beam")
        canvas.create_image(0,y-top,anchor="nw",image=self.frames[int(now*10)%len(self.frames)])
        if self.win.state() == "withdrawn":
            self.win.deiconify()
            nonactivating(self.win, click_through=True)

    def start(self, destination, work, on_done, on_error):
        """Run work on arrival, then return before reporting completion."""
        if self.active or self.closed:
            return False
        self.mission = (work, on_done, on_error, threading.Event())
        self.tracking = None
        self.outcome = None
        self.visible = True
        self.position = self.dock()
        self._travel("outbound", self.clamp(destination))
        self._schedule()
        return True

    def _travel(self, state, destination):
        self.state = state
        self.started = time.monotonic()
        self.origin, self.destination = self.position, destination
        self.duration = flight_duration(self.origin,self.destination)

    def _work(self):
        work,_,_,cancelled = self.mission
        self.state = "working"
        self.started = time.monotonic()
        def run():
            try:
                if cancelled.is_set():
                    raise RuntimeError("Action cancelled.")
                self.results.put((True, work(cancelled)))
            except Exception as exc:
                self.results.put((False, str(exc)))
        threading.Thread(target=run, daemon=True).start()

    def cancel(self):
        if not self.active or not self.mission:
            return False
        self.mission[3].set()
        if self.state == "outbound":
            self.outcome = (False, "Action cancelled before starting.")
            self._travel("returning",self.dock())
        return True

    def _advance(self, now):
        if self.state in ("outbound","returning"):
            t = (now-self.started)/self.duration
            self.position = flight_point(self.origin,self.destination,t)
            if t >= 1:
                self.position = self.destination
                if self.state == "outbound":
                    self._work()
                else:
                    _,on_done,on_error,_ = self.mission
                    success,result = self.outcome
                    self.mission = None
                    self.state = "idle"
                    self.tracking = None
                    self.conceal()
                    (on_done if success else on_error)(result)
        elif self.state == "working":
            if self.outcome is None:
                try:
                    self.outcome = self.results.get_nowait()
                except queue.Empty:
                    pass
            # Allow a short visible work animation even for instant shell actions.
            if self.outcome is not None and now-self.started >= .32:
                if self.tracking:
                    self._render(now)
                self._travel("returning", self.dock())

    def _schedule(self):
        if self.timer is None and not self.closed and self.active:
            self.timer = self.root.after(20 if self.active else 90, self._tick)

    def _tick(self):
        self.timer = None
        if self.closed:
            return
        now = time.monotonic()
        self._advance(now)
        self._render(now)
        if not self.active and not self.visible and self.win:
            self.win.withdraw()
        self._schedule()

    def close(self):
        self.closed = True
        if self.mission:
            self.mission[3].set()
        if self.timer is not None:
            try:
                self.root.after_cancel(self.timer)
            except tk.TclError:
                pass
        if self.win:
            try:
                self.win.destroy()
            except tk.TclError:
                pass
