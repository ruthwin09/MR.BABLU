"""Single visual action per explicit request, with local preview and focus checks."""
import ctypes
from ctypes import wintypes
import time
import tkinter as tk
from PIL import ImageGrab, ImageDraw, ImageTk
import desktop_focus
import visual

user = ctypes.windll.user32
user.WindowFromPoint.argtypes = [wintypes.POINT]
user.WindowFromPoint.restype = wintypes.HWND
user.GetAncestor.argtypes = [wintypes.HWND,wintypes.UINT]
user.GetAncestor.restype = wintypes.HWND


def owner(point):
    return user.GetAncestor(user.WindowFromPoint(wintypes.POINT(*point)),2)


def execute(window, points, patches, cancelled):
    def guard():
        if cancelled.is_set() or desktop_focus.foreground()!=window:
            raise RuntimeError("Action stopped. Focus changed or you cancelled.")
    guard()
    for point,(box,pixels) in zip(points,patches):
        if owner(point)!=window or ImageGrab.grab(bbox=box).tobytes()!=pixels:
            raise RuntimeError("Target changed. Please request a fresh preview.")
    guard()
    if user.GetAsyncKeyState(1)&0x8000 or not user.SetCursorPos(*points[0]):
        raise RuntimeError("Mouse unavailable.")
    time.sleep(.1)
    guard()
    if owner(points[0])!=window:
        raise RuntimeError("Target changed.")
    try:
        user.mouse_event(2,0,0,0,0)
        if len(points)==2:
            for i in range(1,41):
                guard()
                xy = tuple(round(a+(b-a)*i/40) for a,b in zip(*points))
                if not user.SetCursorPos(*xy):
                    raise RuntimeError("Mouse movement interrupted.")
                time.sleep(.016)
    finally:
        user.mouse_event(4,0,0,0,0)


class VisualTask:
    def __init__(self, root, launch, log):
        self.root,self.launch,self.log = root,launch,log
        self.token = self.box = None

    def cancel(self):
        self.token = None
        if self.box:
            self.box.destroy()
            self.box = None

    def start(self, provider, kind, instruction):
        self.cancel()
        token = self.token = object()
        self.log("Focus the target window. Local screen capture in 3 seconds.")
        def capture():
            if self.token is not token:
                return
            window = desktop_focus.foreground()
            import threading, queue
            results = queue.Queue()
            def run():
                try:
                    visual.check(provider)
                    if not window or desktop_focus.foreground()!=window:
                        raise RuntimeError("Focus changed before capture.")
                    image = ImageGrab.grab()
                    if image.size != (user.GetSystemMetrics(0),user.GetSystemMetrics(1)):
                        raise RuntimeError("Display scaling mismatch. Action cancelled.")
                    points = visual.infer(provider,kind,instruction,image.copy())
                    results.put((image,points))
                except OSError:
                    results.put(f"{provider} unavailable. Check the local server on port {visual.PROVIDERS[provider][0]}.")
                except RuntimeError as exc:
                    results.put(str(exc))
                except Exception:
                    results.put("No valid target returned. Try a more specific request.")
            def poll():
                if token is not self.token:
                    return
                try:
                    result = results.get_nowait()
                except queue.Empty:
                    self.root.after(100,poll)
                    return
                if isinstance(result,str):
                    self.cancel()
                    self.log(result)
                    return
                image,points = result
                if desktop_focus.foreground()!=window or any(owner(p)!=window for p in points):
                    self.cancel()
                    self.log("Target outside the focused window. Action cancelled.")
                    return
                self.preview(window,image,points,kind)
            threading.Thread(target=run,daemon=True).start()
            poll()
        self.root.after(3000,capture)

    def preview(self,window,image,points,kind):
        patches = []
        for x,y in points:
            box = (max(0,x-12),max(0,y-12),min(image.width,x+13),min(image.height,y+13))
            patches.append((box,image.crop(box).tobytes()))
        draw = ImageDraw.Draw(image)
        if len(points)==2:
            draw.line(points,fill="#00dafa",width=5)
        for i,(x,y) in enumerate(points):
            draw.ellipse((x-21,y-21,x+21,y+21),outline="#ff4040" if not i else "#00dafa",width=6)
        image.thumbnail((min(880,self.root.winfo_screenwidth()-60),self.root.winfo_screenheight()-160))
        box = self.box = tk.Toplevel(self.root)
        box.title("Scout | Confirm "+kind)
        box.attributes("-topmost",True)
        box.photo = ImageTk.PhotoImage(image)
        tk.Label(box,image=box.photo).pack()
        tk.Label(box,text="Click the red circle" if kind=="click" else "Drag from red to blue").pack()
        def accept():
            self.cancel()
            self.launch(points[0],lambda stop:execute(window,points,patches,stop))
        tk.Button(box,text="Cancel",command=self.cancel).pack(side="left")
        tk.Button(box,text="Confirm "+kind,command=accept).pack(side="right")
        box.protocol("WM_DELETE_WINDOW",self.cancel)
        box.bind("<Escape>",lambda _:self.cancel())
        box.after(30000,self.cancel)
