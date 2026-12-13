"""Dev-only synthetic keyboard/mouse input helpers for testing Dr. Nibbles."""

from __future__ import annotations

import ctypes
import math
import time
from ctypes import wintypes

user32 = ctypes.windll.user32

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_ABSOLUTE = 0x8000
MOUSEEVENTF_VIRTUALDESK = 0x4000
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(wintypes.ULONG)),
    ]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


def _send(*inputs: INPUT) -> None:
    array = (INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), array, ctypes.sizeof(INPUT))


def _mouse(flags: int, dx: int = 0, dy: int = 0) -> INPUT:
    return INPUT(type=INPUT_MOUSE, mi=MOUSEINPUT(dx, dy, 0, flags, 0, None))


def _key(vk: int = 0, scan: int = 0, flags: int = 0) -> INPUT:
    return INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(vk, scan, flags, 0, None))


def move(x: int, y: int) -> None:
    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
    ax = int(round((x - vx) * 65535 / max(1, vw - 1)))
    ay = int(round((y - vy) * 65535 / max(1, vh - 1)))
    _send(_mouse(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK, ax, ay))


def move_rel(dx: int, dy: int) -> None:
    _send(_mouse(MOUSEEVENTF_MOVE, dx, dy))


def click(x: int, y: int, button: str = "left", hold: float = 0.04) -> None:
    move(x, y)
    time.sleep(0.12)
    down, up = (
        (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP)
        if button == "left"
        else (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP)
    )
    _send(_mouse(down))
    time.sleep(hold)
    _send(_mouse(up))
    time.sleep(0.08)


def drag(x0: int, y0: int, x1: int, y1: int, duration: float = 0.45, steps: int = 18) -> None:
    move(x0, y0)
    time.sleep(0.15)
    _send(_mouse(MOUSEEVENTF_LEFTDOWN))
    time.sleep(0.08)
    for i in range(1, steps + 1):
        t = i / steps
        ease = t * t * (3 - 2 * t)
        move(int(x0 + (x1 - x0) * ease), int(y0 + (y1 - y0) * ease))
        time.sleep(duration / steps)
    time.sleep(0.08)
    _send(_mouse(MOUSEEVENTF_LEFTUP))


def type_text(text: str, per_char: float = 0.012) -> None:
    for ch in text:
        code = ord(ch)
        if ch == "\n":
            _send(_key(0x0D), _key(0x0D, 0, KEYEVENTF_KEYUP))
        else:
            _send(
                _key(0, code, KEYEVENTF_UNICODE),
                _key(0, code, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP),
            )
        time.sleep(per_char)


def press_combo(*vks: int) -> None:
    for vk in vks:
        _send(_key(vk))
        time.sleep(0.02)
    for vk in reversed(vks):
        _send(_key(vk, 0, KEYEVENTF_KEYUP))
        time.sleep(0.02)


def key(vk: int) -> None:
    _send(_key(vk), _key(vk, 0, KEYEVENTF_KEYUP))


def foreground_title() -> str:
    hwnd = user32.GetForegroundWindow()
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


if __name__ == "__main__":
    move(600, 500)
    print("moved, foreground:", foreground_title())
