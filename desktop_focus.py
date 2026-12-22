"""Find and verify the user's focused field without clicking or reading text."""
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import json
import math
import subprocess


user = ctypes.windll.user32
user.GetForegroundWindow.restype = wintypes.HWND
user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user.GetWindowThreadProcessId.restype = wintypes.DWORD


class GUIThreadInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("hwndActive", wintypes.HWND), ("hwndFocus", wintypes.HWND),
                ("hwndCapture", wintypes.HWND), ("hwndMenuOwner", wintypes.HWND),
                ("hwndMoveSize", wintypes.HWND), ("hwndCaret", wintypes.HWND),
                ("rcCaret", wintypes.RECT)]


user.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(GUIThreadInfo)]
user.GetGUIThreadInfo.restype = wintypes.BOOL
user.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
user.ClientToScreen.restype = wintypes.BOOL


def foreground():
    return user.GetForegroundWindow()


def gui_info(hwnd):
    thread = user.GetWindowThreadProcessId(hwnd, None)
    info = GUIThreadInfo()
    info.cbSize = ctypes.sizeof(info)
    if not thread or not user.GetGUIThreadInfo(thread, ctypes.byref(info)):
        raise RuntimeError("I could not identify the focused text field.")
    return info


def caret_point(info):
    if not info.hwndCaret:
        return None
    rect = info.rcCaret
    point = wintypes.POINT(rect.left, (rect.top+rect.bottom)//2)
    if user.ClientToScreen(info.hwndCaret, ctypes.byref(point)):
        return (point.x, point.y)
    return None


# UI Automation metadata only. The field's value, text, screenshot and
# surrounding document are deliberately never queried.
UIA_FIELD = r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$e=[Windows.Automation.AutomationElement]::FocusedElement
if ($null -eq $e) { exit 2 }
$c=$e.Current
$r=$c.BoundingRectangle
$readOnly=$false
$v=$null
if($e.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$v)){
  $readOnly=$v.Current.IsReadOnly
}
$data=@{kind=$c.ControlType.ProgrammaticName;password=$c.IsPassword;
        enabled=$c.IsEnabled;focused=$c.HasKeyboardFocus;readonly=$readOnly;
        box=@($r.Left,$r.Top,$r.Width,$r.Height);id=@($e.GetRuntimeId())}
$data | ConvertTo-Json -Compress
"""


def accessible_field():
    try:
        proc = subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",UIA_FIELD],
                              capture_output=True,text=True,timeout=2.5,creationflags=0x08000000)
        if proc.returncode == 0 and proc.stdout.strip():
            return json.loads(proc.stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return None


def editable_field(meta):
    return bool(meta and meta.get("kind") == "ControlType.Edit" and meta.get("enabled")
                and meta.get("focused") and not meta.get("password") and not meta.get("readonly"))


@dataclass(frozen=True)
class Target:
    window: int
    focus: int
    point: tuple
    runtime_id: tuple = ()
    bounds: tuple = ()

    def matches(self, check_accessibility=False):
        try:
            if foreground() != self.window or gui_info(self.window).hwndFocus != self.focus:
                return False
            if check_accessibility and self.runtime_id:
                current = accessible_field()
                return editable_field(current) and tuple(current.get("id", ())) == self.runtime_id
            return True
        except (RuntimeError, OSError):
            return False


def capture(expected=None):
    """Capture the focused edit field and its screen position, never move focus."""
    window = foreground()
    if not window or (expected and expected != window):
        raise RuntimeError("Select the destination text box and try again.")
    info = gui_info(window)
    if not info.hwndFocus:
        raise RuntimeError("Click a text box before asking me to type.")
    point = caret_point(info)
    meta = accessible_field()
    if foreground() != window or gui_info(window).hwndFocus != info.hwndFocus:
        raise RuntimeError("Focus changed. No text was entered.")
    if meta and (meta.get("password") or meta.get("readonly")):
        raise RuntimeError("This field is protected or read-only. No text was entered.")
    if editable_field(meta):
        x,y,w,h = meta["box"]
        if all(math.isfinite(v) for v in (x,y,w,h)) and w > 0 and h > 0:
            if point is None or not (x <= point[0] <= x+w and y <= point[1] <= y+h):
                point = (round(x+min(25,w/2)),round(y+h/2))
            return Target(window,info.hwndFocus,point,tuple(meta.get("id",())),(x,y,w,h))
    if point is not None:
        return Target(window,info.hwndFocus,point)
    raise RuntimeError("I couldn't locate an editable field. Click inside the text box and try again.")
