"""Blender-rendered, click-through UFO with an action-synchronized flight."""
import math
import desktop_focus
import queue
import threading
import time
import tkinter as tk
from tkinter import font
from pathlib import Path

from overlay import nonactivating

WIDTH, HEIGHT = 51, 39
GLOW = 8
APPEAR = .28
DISAPPEAR = .34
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
        self.presence = 1.0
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

    def follow(self, field, count, text="", endpoint=None):
        # Only the Tk thread measures fonts and draws the overlay.
        self.tracking = field,count,text,endpoint

    def _target(self):
        if self.state != "working" or not self.tracking:
            return None
        field,count,text,point = self.tracking
        bounds = getattr(field,"bounds",())
        try:
            info = desktop_focus.gui_info(field.window)
            if info.hwndFocus != field.focus:
                return None
            if point is None:
                point = desktop_focus.caret_point(info)
        except (OSError,RuntimeError):
            pass
        if bounds:
            left,top,width,height = bounds
            if point and not (left <= point[0] < left+width and top <= point[1] < top+height):
                point = None
        if point is None:
            x,y = field.point
            if text and count:
                size = max(11,min(20,round(height*.48))) if bounds else 15
                if getattr(self,"_size",None) != size:
                    self._font = font.Font(root=self.root,family="Segoe UI",size=-size)
                    self._size = size
                x += self._font.measure(text[:count])
            elif count:
                x += count*7
        else:
            x,y = point
        if bounds:
            dx,dy = min(GLOW,width/2),min(GLOW,height/2)
            x = max(left+dx,min(x,left+width-dx))
            y = max(top+dy,min(y,top+height-dy))
        if not (getattr(self.rect,"left",0) <= x < self.rect.right and
                getattr(self.rect,"top",0) <= y < self.rect.bottom):
            return None
        return round(x),round(y)

    def _glow(self, x, y, now):
        # Keep the bright core small enough to leave the letters readable.
        pulse = .5 + .5*math.sin(now*7)
        bounds = getattr(self.tracking[0],"bounds",())
        radius = 6 + 2*pulse
        if bounds:
            radius = min(radius,bounds[2]/2,bounds[3]/2)
        for scale,color in ((1,"#168aa9"),(.83,"#15bcd5"),(.67,"#23dfeb"),
                            (.51,"#62f5ff"),(.37,"#b4ffff"),(.23,"#ffffff")):
            r = radius*scale
            stipple = "gray25" if scale > .9 else "gray50" if scale > .75 else ""
            self.label.create_oval(x-r,y-r,x+r,y+r,fill=color,outline="",
                                   stipple=stipple,tags="glow")

    def _dock_light(self):
        # A contracting halo and three tiny glints stay inside the UFO footprint.
        t = self.presence
        radius = 3 + 20*math.sin(math.pi*t)
        cx = WIDTH/2
        self.label.create_oval(cx-radius,30-radius*.22,cx+radius,30+radius*.22,
                               outline="#78f9ff",width=2,tags="dock")
        for x,y,offset in ((8,21,0),(41,19,.17),(16,14,.3)):
            size = 3*math.sin(math.pi*t)**2
            y -= 11*t + offset*8
            self.label.create_line(x-size,y,x+size,y,fill="#caffff",tags="dock")
            self.label.create_line(x,y-size,x,y+size,fill="#caffff",tags="dock")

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
        left,top,right,bottom = x,y,x+WIDTH,y+HEIGHT
        if point:
            px,py = point
            left,top = min(x,px-GLOW),min(y,py-GLOW)
            right,bottom = max(right,px+GLOW+1),max(bottom,py+GLOW+1)
        self.win.geometry(f"{right-left}x{bottom-top}+{left}+{top}")
        canvas = self.label
        canvas.delete("all")
        t = self.presence
        self.win.attributes("-alpha",t*t*(3-2*t))
        if point:
            self._glow(px-left,py-top,now)
        if 0 < t < 1:
            self._dock_light()
        lift = round(5*(1-t))
        canvas.create_image(x-left,y-top+lift,anchor="nw",image=self.frames[int(now*10)%len(self.frames)])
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
        self.presence = 0.0
        self._travel("outbound", self.clamp(destination))
        self._schedule()
        return True

    def _travel(self, state, destination):
        self.state = state
        self.started = time.monotonic()
        self.origin, self.destination = self.position, destination
        self.flight = flight_duration(self.origin,self.destination)
        # A cancellation during materialization reverses from the current opacity.
        self.initial_presence = self.presence
        if state == "returning" and self.origin == self.destination:
            self.flight = 0.0
        self.duration = self.flight + (APPEAR if state == "outbound" else DISAPPEAR*self.presence)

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
            elapsed = max(0.,now-self.started)
            if self.state == "outbound":
                self.presence = min(1.,elapsed/APPEAR)
                travel = elapsed-APPEAR
            else:
                self.presence = max(0.,self.initial_presence-max(0.,elapsed-self.flight)/DISAPPEAR)
                travel = elapsed
            progress = travel/self.flight if self.flight else 1.
            self.position = flight_point(self.origin,self.destination,progress)
            if elapsed >= self.duration:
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
