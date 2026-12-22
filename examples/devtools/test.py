"""Exercise the WKE DevTools C interface on two offscreen WebViews (Python x64)."""
import ctypes as c
from ctypes import wintypes as wt
import json
from pathlib import Path
import subprocess
import sys
import time

here = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Run with assertions enabled")
if sys.argv[1:2] != ["--child"]:
    # A missing resume would block inside wkeFireMouseEvent, including Python timers.
    dll = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else here.parents[1]/"bin/wke.dll"
    sys.exit(subprocess.run([sys.executable, "-u", __file__, "--child", str(dll)], timeout=20).returncode)

c.windll.kernel32.SetErrorMode(3)
user = c.windll.user32
wke = c.CDLL(sys.argv[2])
ptr, boolean, integer, string = c.c_void_p, c.c_bool, c.c_int, c.c_char_p
Callback = c.CFUNCTYPE(None, ptr, ptr, string)
Timer = c.WINFUNCTYPE(None, ptr, c.c_uint, c.c_size_t, c.c_uint)
user.SetTimer.argtypes = [ptr, c.c_size_t, c.c_uint, Timer]
user.SetTimer.restype = c.c_size_t
user.KillTimer.argtypes = [ptr, c.c_size_t]


def bind(name, result, *args):
    func = getattr(wke, "wke" + name)
    func.argtypes, func.restype = args, result
    return func


create = bind("CreateWebView", ptr)
destroy = bind("DestroyWebView", None, ptr)
load = bind("LoadHTML", None, ptr, string)
ready = bind("IsDocumentReady", boolean, ptr)
attach = bind("AttachDevTools", boolean, ptr, Callback, ptr)
send = bind("SendToDevTools", boolean, ptr, string)
detach = bind("DetachDevTools", boolean, ptr)
mouse = bind("FireMouseEvent", boolean, ptr, integer, integer, integer, integer)
run = bind("RunJS", c.c_longlong, ptr, string)
context = bind("GlobalExec", ptr, ptr)
to_string = bind("JSToTempString", string, ptr, c.c_longlong)
page = (here/"index.html").read_text(encoding="utf8")
line = page.splitlines().index("    total += amount;")
events, frames, values, errors = [], [], [], []
mode = "step"


def evaluate(view, expr):
    return to_string(context(view), run(view, expr.encode())).decode()


def pump(until):
    deadline = time.monotonic() + 3
    msg = wt.MSG()
    while not until():
        assert time.monotonic() < deadline, (errors, events[-2:])
        if user.PeekMessageW(c.byref(msg), None, 0, 0, 1):
            user.TranslateMessage(c.byref(msg))
            user.DispatchMessageW(c.byref(msg))
        else:
            time.sleep(.002)
    assert not errors, errors


def command(number, method, **params):
    data = json.dumps(dict(id=number, method="Debugger."+method, params=params)).encode()
    assert send(target, data)


def response(number):
    pump(lambda: any(e.get("id") == number for e in events))
    return next(e["result"] for e in events if e.get("id") == number)


@Timer
def peer_message(hwnd, msg, timer, tick):
    user.KillTimer(None, timer)
    try:
        assert evaluate(peer, 'document.body.textContent="responsive"') == "responsive"
        print("Peer handled a timer and updated the DOM while the target was paused")
        command(11, "evaluateOnCallFrame", callFrameId=frames[0]["callFrameId"], expression="total")
    except Exception as error:
        errors.append(repr(error))
        detach(target)


@Callback
def receive(view, opaque, data):
    try:
        assert view == target and opaque == 42
        e = json.loads(data)
        events.append(e)
        assert "error" not in e, e
        if e.get("method") == "Debugger.paused":
            stack = e["params"]["callFrames"]
            frame = stack[0]
            frames.append(frame)
            print(mode, frame["functionName"], frame["location"]["lineNumber"] + 1)
            if mode == "detach":
                assert detach(target)
            elif mode == "destroy":
                destroy(target)
            elif mode != "step":
                command(100 + len(frames), "resume")
            elif len(frames) == 1:
                assert user.SetTimer(None, 0, 20, peer_message)
            else:
                if len(frames) == 3:
                    assert stack[1]["functionName"] == "increment"
                expr = "value" if len(frames) == 3 else "total"
                command(10 + len(frames), "evaluateOnCallFrame",
                        callFrameId=frame["callFrameId"], expression=expr)
        elif 11 <= e.get("id", 0) <= 14:
            values.append(e["result"]["result"]["value"])
            command(20 + len(values), ["stepOver", "stepInto", "stepOut", "resume"][len(values)-1])
    except Exception as error:
        errors.append(repr(error))
        detach(target)


def click(expected):
    for message, flags in [(512, 0), (513, 1), (514, 0)]:
        mouse(target, message, 60, 50, flags)
    assert not errors, errors
    if expected is not None:
        assert evaluate(target, 'document.getElementById("total").textContent') == str(expected)


def navigate():
    events.clear()
    load(target, page.encode())
    pump(lambda: ready(target) and any(e.get("method") == "Debugger.breakpointResolved" for e in events))


bind("Initialize", None)()
target, peer = create(), create()
bind("Resize", None, ptr, integer, integer)(target, 600, 300)
load(peer, b"<p>Peer</p>")
pump(lambda: ready(peer))
assert not send(target, b"{}") and not detach(target)
assert attach(target, receive, 42)
assert not attach(target, receive, 42) and not attach(peer, receive, 42)
assert not send(peer, b"{}") and not send(target, None)
command(1, "enable")
# wkeLoadHTML uses file:///dummy for the inline document.
command(2, "setBreakpointByUrl", url="file:///dummy", lineNumber=line)
assert not events
response(1)
breakpoint = response(2)["breakpointId"]
navigate()
click(6)
assert values == [0, 3, 3, 6], values
assert [f["functionName"] for f in frames] == ["increment", "increment", "doubleValue", "increment"]
assert [f["location"]["lineNumber"] for f in frames] == [line, line+1, line-7, line+2]
assert sum(e.get("method") == "Debugger.resumed" for e in events) == 4
print("Local variables:", values, "final DOM: 6")
mode = "reload"
navigate()
click(6)
assert len(frames) == 5
location = frames[-1]["location"]
command(30, "getScriptSource", scriptId=location["scriptId"])
assert "total += amount" in response(30)["scriptSource"]
command(31, "removeBreakpoint", breakpointId=breakpoint)
response(31)
click(18)
assert len(frames) == 5
mode = "pause"
command(32, "pause")
response(32)
click(42)
assert len(frames) == 6
command(33, "setBreakpoint", location=location)
assert response(33)["actualLocation"]["lineNumber"] == line
mode = "detach"
click(90)
assert len(frames) == 7 and not send(target, b"{}")
pump(lambda: attach(target, receive, 42))
command(34, "enable")
response(34)
command(35, "setBreakpointByUrl", url="file:///dummy", lineNumber=line)
response(35)
mode = "destroy"
navigate()
click(None)
assert len(frames) == 8
pump(lambda: attach(peer, receive, 42))
assert detach(peer)
destroy(peer)
bind("Finalize", None)()
print("PASS: breakpoints, reload, step, manual pause, detach, destruction and session reuse")
