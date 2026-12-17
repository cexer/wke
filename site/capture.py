"""Capture the example client only. Optional: pip install pywin32 pillow."""
from pathlib import Path
import ctypes as c
import subprocess
import time

import win32gui as gui
import win32process
import win32ui
from PIL import Image, ImageChops

root = Path(__file__).resolve().parents[1]
out = root / 'build/handbook'
out.mkdir(exist_ok=True, parents=True)
user = c.windll.user32
user.SetProcessDPIAware()


def find(pid):
    found = []
    def visit(h, _):
        if gui.GetClassName(h) == 'wkeWebWindow' and win32process.GetWindowThreadProcessId(h)[1] == pid:
            found.append(h)
    gui.EnumWindows(visit, None)
    return found[0] if found else None


def capture(h):
    _, _, w, height = gui.GetClientRect(h)
    dc = gui.GetDC(h)
    src = win32ui.CreateDCFromHandle(dc)
    dest = src.CreateCompatibleDC()
    bmp = win32ui.CreateBitmap()
    try:
        bmp.CreateCompatibleBitmap(src, w, height)
        old = dest.SelectObject(bmp)
        assert user.PrintWindow(h, dest.GetSafeHdc(), 1)
        dest.SelectObject(old)
        return Image.frombytes('RGB', (w, height), bmp.GetBitmapBits(True), 'raw', 'BGRX')
    finally:
        dest.DeleteDC()
        src.DeleteDC()
        gui.ReleaseDC(h, dc)
        gui.DeleteObject(bmp.GetHandle())


exe = root / 'build/hello/hello.exe'
p = subprocess.Popen([str(exe)], cwd=exe.parent)
try:
    for attempt in range(100):
        h = find(p.pid)
        if h and gui.IsWindowVisible(h):
            break
        time.sleep(.04)
    assert h and user.GetDpiForWindow(h)==96
    time.sleep(.4)
    before = capture(h)
    assert before.getcolors(16) is None
    for msg, key in [(512,0),(513,1),(514,0)]:
        assert find(p.pid)==h
        gui.PostMessage(h, msg, key, 60 | (147 << 16))
    time.sleep(.26)
    after = capture(h)
    diff = ImageChops.difference(before, after).getbbox()
    print('client size', after.size,'changed bounds',diff)
    after.save(out/'counter.png')
    assert diff and diff[2] > 170
finally:
    h = find(p.pid)
    if h:
        gui.PostMessage(h, 16, 0, 0)
    assert p.wait(6)==0
