"""Native wkeRunMessageLoop probe. Run in a separate process for each DLL."""
import argparse
import ctypes as c
import ctypes.wintypes as wt
import json
from pathlib import Path
import statistics
import threading
import time

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--dll", type=Path, default=Path(__file__).resolve().parents[2]/"bin/wke.dll")
parser.add_argument("--interval", type=int, default=16)
parser.add_argument("--flag", action="store_true")
args = parser.parse_args()
assert 1 <= args.interval <= 50
user = c.windll.user32
kernel = c.windll.kernel32
dll = c.CDLL(str(args.dll.resolve()))
P = c.c_void_p
I = c.c_int
B = c.c_bool
paint_type = c.CFUNCTYPE(None,P,P,P,I,I,I,I)
js_type = c.CFUNCTYPE(c.c_int64,P)


def bind(name, result, *params):
    func = getattr(dll, "wke" + name)
    func.restype = result
    func.argtypes = params
    return func


run = bind("RunMessageLoop",I,c.POINTER(B))
frames = []
updates = []
clock = time.perf_counter_ns


@paint_type
def painted(view, context, dc, x, y, width, height):
    now = clock()
    color = c.windll.gdi32.GetPixel(P(dc), 10, 10)
    if color >> 8 == 0x6622 and (not frames or frames[-1][1] != color):
        frames.append((now,color))


@js_type
def frame(state):
    updates.append(clock())
    return undefined(state)


def cycles():
    result = c.c_ulonglong()
    if not kernel.QueryThreadCycleTime(P(-2), c.byref(result)):
        raise c.WinError()
    return result.value


def thread_time():
    values = [c.c_ulonglong() for _ in range(4)]
    if not kernel.GetThreadTimes(P(-2), *(c.byref(v) for v in values)):
        raise c.WinError()
    return (values[2].value + values[3].value)/10000


def measure(seconds, flag=False):
    done = B(False)
    owner = kernel.GetCurrentThreadId()
    def stop():
        done.value = True
        if not flag:
            user.PostThreadMessageW(owner, 0x12, 0, 0)
    timer = threading.Timer(seconds,stop)
    timer.start()
    start = clock()
    cpu = thread_time()
    count = cycles()
    rc = run(c.byref(done) if flag else None)
    delta = cycles()-count
    used = thread_time()-cpu
    duration = (clock()-start)/1e6
    timer.join()
    assert rc == 0 and done.value
    return dict(elapsed_ms=round(duration,2),cpu_ms=round(used,3),cycles=delta)


bind("Initialize",None)()
undefined = bind("JSUndefined",c.c_int64,P)
bind("JSBindFunction",None,c.c_char_p,js_type,c.c_uint)(b"frame",frame,0)
view = bind("CreateWebView",P)()
assert view
try:
    bind("Resize",None,P,I,I)(view,880,660)
    bind("OnPaintUpdated",None,P,paint_type,P)(view,painted,None)
    load = bind("LoadHTML",None,P,c.c_char_p)
    load(view,b"<html><body>Idle</body></html>")
    measure(.7)
    idle = measure(3,args.flag)
    load(view, ("""<body style="margin:0"><div id="box" style="width:100px;height:80px"></div>
    <script>var n=0, start=Date.now(), box=document.getElementById("box");
    var timer=setInterval(function(){
        box.style.backgroundColor="rgb("+(++n%256)+",34,102)";
        frame();
        if(Date.now()-start>=3000) clearInterval(timer);
    },INTERVAL);</script>""").replace("INTERVAL",str(args.interval)).encode())
    active = measure(3.5,args.flag)
    assert len(frames)>10 and len(updates)>10
    gaps = [(b[0]-a[0])/1e6 for a,b in zip(frames,frames[1:])]
    elapsed = (updates[-1]-updates[0])/1e9
    print(json.dumps(dict(dll=str(args.dll),interval=args.interval,flag=args.flag,idle=idle,
        active=active,js=len(updates),frames=len(frames),fps=round((len(frames)-1)/elapsed,2),
        median_ms=round(statistics.median(gaps),2),p95_ms=round(sorted(gaps)[int(.95*len(gaps))],2))))
finally:
    bind("DestroyWebView",None,P)(view)
    bind("Finalize",None)()
