"""Windows notification-area restart control on the existing Tk event loop."""
import ctypes as ct
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import sys

CALLBACK = 0x8000 + 42
LEFT_UP = 0x0202
NC_DESTROY = 0x0082
ADD, DELETE = 0, 2
PROC = ct.WINFUNCTYPE(ct.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM,
                      ct.c_size_t, ct.c_size_t)


class IconData(ct.Structure):
    # NOTIFYICONDATAW through the v2 fields
    _fields_ = [
        ("size", w.DWORD), ("window", w.HWND), ("uid", w.UINT),
        ("flags", w.UINT), ("message", w.UINT), ("icon", w.HICON),
        ("tip", w.WCHAR * 128), ("state", w.DWORD), ("mask", w.DWORD),
        ("info", w.WCHAR * 256), ("version", w.UINT),
        ("title", w.WCHAR * 64), ("info_flags", w.DWORD)
    ]


def api(lib, name, result, *args):
    function = getattr(ct.WinDLL(lib), name)
    function.argtypes = args
    function.restype = result
    return function


notify = api("shell32", "Shell_NotifyIconW", w.BOOL, w.DWORD, ct.POINTER(IconData))
install = api("comctl32", "SetWindowSubclass", w.BOOL, w.HWND, PROC, ct.c_size_t, ct.c_size_t)
forward = api("comctl32", "DefSubclassProc", ct.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
load = api("user32", "LoadImageW", w.HANDLE, w.HINSTANCE, w.LPCWSTR, w.UINT, ct.c_int, ct.c_int, w.UINT)
destroy = api("user32", "DestroyIcon", w.BOOL, w.HICON)
register = api("user32", "RegisterWindowMessageW", w.UINT, w.LPCWSTR)
ancestor = api("user32", "GetAncestor", w.HWND, w.HWND, w.UINT)


class RestartIcon:
    def __init__(self, root, request):
        root.update_idletasks()
        hwnd = ancestor(root.winfo_id(), 2)  # GA_ROOT receives Explorer broadcasts
        self.created = register("TaskbarCreated")
        self.request = request
        self.proc = PROC(self.handle)
        path = Path(__file__).with_name("assets") / "restart.ico"
        icon = load(None, str(path), 1, 0, 0, 0x10 | 0x40)
        self.data = IconData(ct.sizeof(IconData), hwnd, 1, 7, CALLBACK,
                             icon, "Restart BABLU")
        self.visible = False
        if icon and install(hwnd, self.proc, 1, 0):
            self.root = root
            self.add()
        elif icon:
            destroy(icon)
            self.data.icon = None

    def add(self, retries=5):
        if self.visible or not self.data.icon:
            return
        self.visible = bool(notify(ADD, self.data))
        if not self.visible and retries:
            self.root.after(2000, self.add, retries - 1)

    def handle(self, hwnd, msg, key, value, uid, ref):
        if msg == CALLBACK and key == self.data.uid:
            if value == LEFT_UP:
                self.request()
            return 0
        if msg == self.created and self.created:
            self.visible = False
            self.add()
        if msg == NC_DESTROY:
            notify(DELETE, self.data)
            destroy(self.data.icon)
            self.data.icon = None
            self.visible = False
        return forward(hwnd, msg, key, value)


def relaunch(script, args):
    # Always bring the pet back, even after a hidden start.
    exe = Path(sys.executable)
    pythonw = exe.with_name("pythonw.exe")
    flags = ["--standby"] if {"--standby", "--hidden"}.intersection(args) else []
    return subprocess.Popen([str(pythonw if pythonw.exists() else exe),
                             str(Path(script).resolve()), *flags],
                            creationflags=subprocess.CREATE_NO_WINDOW)
