"""Small Win32 layer: click-through, no-activate, global idle time, clipboard counter."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_LAYERED = 0x00080000
WS_EX_NOACTIVATE = 0x08000000

HWND_TOPMOST = wintypes.HWND(-1)
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_SHOWWINDOW = 0x0040

WM_MOUSEACTIVATE = 0x0021
MA_NOACTIVATE = 3


class MSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("message", ctypes.c_uint),
        ("wParam", ctypes.c_size_t),
        ("lParam", ctypes.c_ssize_t),
        ("time", ctypes.c_uint),
        ("pt_x", ctypes.c_long),
        ("pt_y", ctypes.c_long),
    ]

user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
user32.SetWindowLongW.restype = ctypes.c_long
user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.SetWindowPos.restype = wintypes.BOOL
user32.GetForegroundWindow.argtypes = []
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetClipboardSequenceNumber.argtypes = []
user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
user32.GetLastInputInfo.argtypes = [ctypes.c_void_p]
user32.GetLastInputInfo.restype = wintypes.BOOL
kernel32.GetTickCount.argtypes = []
kernel32.GetTickCount.restype = wintypes.DWORD


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def idle_seconds() -> float:
    """Seconds since the last keyboard or mouse input anywhere on the system."""
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    now = kernel32.GetTickCount()
    elapsed = (int(now) - int(info.dwTime)) & 0xFFFFFFFF
    return elapsed / 1000.0


def clipboard_sequence() -> int:
    return int(user32.GetClipboardSequenceNumber())


def foreground_window() -> int:
    return int(user32.GetForegroundWindow() or 0)


def hwnd_of(widget) -> int:
    return int(widget.winId())


def add_extended_styles(hwnd: int, styles: int) -> None:
    current = user32.GetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE)
    user32.SetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE, current | styles)


def set_click_through(hwnd: int, enabled: bool) -> None:
    """WS_EX_TRANSPARENT makes the whole window transparent to the mouse."""
    current = user32.GetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE)
    updated = current | WS_EX_TRANSPARENT if enabled else current & ~WS_EX_TRANSPARENT
    if updated != current:
        user32.SetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE, updated)


def make_no_activate(hwnd: int) -> None:
    add_extended_styles(hwnd, WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)


def keep_on_top(hwnd: int) -> None:
    user32.SetWindowPos(
        wintypes.HWND(hwnd),
        HWND_TOPMOST,
        0,
        0,
        0,
        0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE,
    )


def is_click_through(hwnd: int) -> bool:
    return bool(user32.GetWindowLongW(wintypes.HWND(hwnd), GWL_EXSTYLE) & WS_EX_TRANSPARENT)
