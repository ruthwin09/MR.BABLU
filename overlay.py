"""Windows overlay styles: keep animations from stealing keyboard focus."""
import ctypes
from ctypes import wintypes


def nonactivating(window, click_through=False):
    window.update_idletasks()
    user = ctypes.windll.user32
    user.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user.GetAncestor.restype = wintypes.HWND
    hwnd = user.GetAncestor(window.winfo_id(), 2) or window.winfo_id()
    get_style = user.GetWindowLongW
    get_style.argtypes = [wintypes.HWND, ctypes.c_int]
    get_style.restype = ctypes.c_long
    set_style = user.SetWindowLongW
    set_style.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    set_style.restype = ctypes.c_long
    # NOACTIVATE, TOOLWINDOW, and optionally TRANSPARENT. Preserve Tk's
    # existing layered/color-key bits.
    style = get_style(hwnd, -20) | 0x08000000 | 0x00000080
    if click_through:
        style |= 0x00000020
    set_style(hwnd, -20, style)
    user.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int,
                                  ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010 | 0x0020)
