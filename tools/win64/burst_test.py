"""Exercise WKE painting with an already full Win32 queue. Requires pywin32."""
import ctypes as c
import sys
import time
from pathlib import Path
import win32api
import win32gui as gui

dll = c.CDLL(str(Path(sys.argv[1]).resolve()))
dll.wkeInitialize()
dll.wkeCreateWebView.restype = c.c_void_p
view = c.c_void_p(dll.wkeCreateWebView())
assert view.value
dll.wkeResize(view, 200, 100)
dll.wkeLoadHTML(view, b"<body>Queue test</body>")
dll.wkeSetRepaintInterval(view, 1)
paint = c.CFUNCTYPE(None, c.c_void_p, c.c_void_p, c.c_void_p, *([c.c_int]*4))
samples = []
handled = 0
count = 240


@paint
def painted(*args):
    samples.append((handled, time.perf_counter()))


def handle(hwnd, msg, wp, lp):
    global handled
    if msg != 0x8210:
        return gui.DefWindowProc(hwnd, msg, wp, lp)
    handled += 1
    dll.wkeAddDirtyArea(view, 0, 0, 20, 20)
    # Simulate a moderately expensive handler without changing timer resolution.
    deadline = time.perf_counter() + .0004
    while time.perf_counter() < deadline:
        pass
    return 0


wc = gui.WNDCLASS()
wc.lpfnWndProc = handle
wc.lpszClassName = "WKEQueueTest"
wc.hInstance = win32api.GetModuleHandle(None)
atom = gui.RegisterClass(wc)
hwnd = gui.CreateWindow(atom, "", 0, 0, 0, 0, 0, -3, 0, wc.hInstance, None)
try:
    dll.wkeOnPaintUpdated(view, painted, None)
    for i in range(count):
        gui.PostMessage(hwnd, 0x8210, i, 0)
    # Use an ordinary posted WM_QUIT so it follows the work in FIFO order.
    c.windll.user32.PostThreadMessageW(win32api.GetCurrentThreadId(), 0x12, 37, 0)
    result = dll.wkeRunMessageLoop(None)
    assert result == 37 and handled == count and len(samples) > 1
    gaps = sorted((b[1]-a[1])*1000 for a,b in zip(samples,samples[1:]))
    print(sys.argv[1], "paints",len(samples),"median_ms",round(gaps[len(gaps)//2],3),
          "max_ms",round(max(gaps),3),"quit",result)
finally:
    gui.DestroyWindow(hwnd)
    dll.wkeDestroyWebView(view)
    dll.wkeFinalize()
