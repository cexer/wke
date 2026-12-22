# WKE

[简体中文](README.zh_CN.md) · [Documentation](https://cexer.github.io/wke/) · [C API reference](https://cexer.github.io/wke/api.html) · [Win64 SDK](include/wke.h)

Build Windows desktop UIs with HTML, CSS, JavaScript and a native C API. The default target is x64. WKE can create a native window or draw into a memory DC that your existing Win32 window displays. JavaScript runs in the host process, so a page can call a C function and use its return value immediately.

The [ZionJS component gallery](https://github.com/cexer/zionjs/blob/master/bin/tests/gallary.xml) runs the same XML on WKE in three themes. Select a screenshot to see it at full size.

[![ZionJS · Win98](https://cexer.github.io/zionjs/gallery/en_US/win98-gallery.png)](https://cexer.github.io/zionjs/gallery/en_US/win98-gallery.png)

| Windows XP · Luna | Modern |
| --- | --- |
| [![ZionJS · Windows XP](https://cexer.github.io/zionjs/gallery/en_US/winxp-gallery.png)](https://cexer.github.io/zionjs/gallery/en_US/winxp-gallery.png) | [![ZionJS · Modern](https://cexer.github.io/zionjs/gallery/en_US/default-gallery.png)](https://cexer.github.io/zionjs/gallery/en_US/default-gallery.png) |

The current x64 build is **1.3.1.5**, based on WebKit 98096. Use it for trusted local interfaces, tools and panels. It shares the process and privileges of its host. Keep untrusted web content away from native bindings. Target ES5 and test CSS on this engine before depending on new layout features.

## Run the example

[![WKE Win64 counter showing the result of a JavaScript call to C](https://cexer.github.io/wke/counter.png)](examples/hello/main.c)

Install the VS 2022 Desktop development with C++ workload and a Windows SDK. Build the [counter](examples/hello/main.c) at the repository root with the bundled 64-bit SDK.

```bat
build.bat sdk
build\vs2022\SDK\hello.exe
```

Click **+1**. JavaScript invokes a native callback and displays the integer it returns. For a self-test, run `build\vs2022\SDK\hello.exe --test`. It clicks the page button, closes the window and returns zero on success.

## Build the x64 engine

Install Visual Studio 2022 with Desktop development with C++ and a Windows SDK. Preserve source line endings with `git -c core.autocrlf=false clone https://github.com/cexer/wke.git`.

1. Install Python 3.10+, CMake and Ninja. Follow the [offline build guide](tools/win64/README.md) to set `WKE_PORT_KIT` and `WKE_DEPS` to local source directories. Skip this step for the SDK example above.
2. Run `build.bat` at the repository root. Alternatively, open [wke.sln](vs2022/wke.sln) with `vs2022.bat` and build **Release | x64**. The solution builds WebCore and its dependencies, then WKE and the example.
3. Find the DLL, import library and example under `build\vs2022\Release\`. Run `build\vs2022\Release\hello.exe --test` to check the JavaScript callback and shutdown.

VS 2008 and the other legacy solutions target **32-bit Win32** only. For maintenance, run `vs2008.bat`, build WebCore first, then wke. The old binaries remain in `demo/bin` and `demo/libwke`.

## Add WKE to your application

1. Include [include/wke.h](include/wke.h) and link [lib/wke.lib](lib/wke.lib).
2. Copy `wke.dll` beside the EXE. The target machine needs a compatible x64 Microsoft Visual C++ runtime. Keep the header, import library and DLL from the same build.
3. Initialize on the UI thread. Create a window, load the document and pump messages. Finalize after all views have been destroyed.

```c
#include <windows.h>
#include "wke.h"

static void WKE_CALL closed(wkeWebView* view, void* context) {
    PostQuitMessage(0);
}

int main(void) {
    wkeInitialize();
    wkeWebView* view = wkeCreateWebWindow(
        WKE_WINDOW_TYPE_POPUP, NULL, 100, 100, 500, 280);
    if (!view) {
        wkeFinalize();
        return 1;
    }
    wkeOnWindowDestroy(view, closed, NULL);
    wkeLoadHTML(view, "<!doctype html><h1>Hello, WKE</h1>");
    wkeShowWindow(view, true);
    int result = wkeRunMessageLoop(NULL);
    wkeFinalize();
    return result;
}
```

In this example closing the popup destroys its view. The callback posts `WM_QUIT` on the UI thread. Do not destroy the same pointer again.

## Debug JavaScript in a WebView

Run the [offscreen counter demo](examples/devtools/index.html) with 64-bit Python from the SDK root.

    python examples/devtools/test.py

Call `wkeAttachDevTools(view, callback, opaque)` on the UI thread. Send a UTF-8 JSON request such as `{"id":1,"method":"Debugger.enable"}` through `wkeSendToDevTools`. Pump Win32 messages and wait for the matching reply before loading a page that needs startup breakpoints. A successful send means the request was queued. Copy callback data before returning. `wkeDetachDevTools` stops callbacks and resumes a paused target. Cleanup is deferred when invoked inside a callback or pause.

The [test client](examples/devtools/test.py) sets a zero-based line breakpoint, inspects locals, steps into and out of a function and checks the updated DOM. This WebKit protocol supports one attached target per process. Keep the client trusted and avoid synchronous waits in callbacks. A pause request needs the UI thread to dispatch it.

## Choose how to host the page

| If you need… | Start with | Your responsibility |
| --- | --- | --- |
| A standalone HTML window | [wkeCreateWebWindow](https://cexer.github.io/wke/windows.html) | Register callbacks and decide when the app exits |
| Content inside an existing HWND | [wkeCreateWebView](https://cexer.github.io/wke/rendering.html) | Resize, forward input, handle invalidation and paint |
| Commands shared with JavaScript | [wkeJSBindFunction](https://cexer.github.io/wke/javascript.html) | Validate arguments and control which pages can call the host |

An embedded view signals its first pending change with `wkeOnRepaintRequested`. Invalidate the host window there. In `WM_PAINT` call `wkeRepaintIfNeeded` and copy the result from `wkeGetViewDC`. Windows can merge multiple changes before painting. The [rendering guide](https://cexer.github.io/wke/rendering.html) shows the complete sequence.

## Built with WKE

### [ZionJS](https://github.com/cexer/zionjs)

ZionJS uses LuaJIT to compile XML component templates into HTML that WKE renders in the same process.

### [ZTrayIt](https://github.com/cexer/ztrayit)

ZTrayIt builds its [settings window](https://github.com/cexer/ztrayit/blob/master/bin/ui/app.xml) with ZionJS and WKE. The native application keeps its own message loop to manage tray icons and windows.

[![ZTrayIt global settings](https://cexer.github.io/wke/ztrayit.png)](https://cexer.github.io/wke/ztrayit.png)

## Repository map

| Path | Purpose |
| --- | --- |
| [bin/](bin/) · [include/](include/) · [lib/](lib/) | Default x64 runtime, header and import library |
| [vs2022/](vs2022/) | 64-bit solution and projects |
| [wke/](wke/) | C entry points, views, native windows and JavaScript bindings |
| [Source/](Source/) | WebCore and JavaScriptCore |
| [tools/win64/](tools/win64/) | Offline x64 build recipe and required external inputs |
| [examples/hello/](examples/hello/) | Minimal C application with a working native callback |
| [3rd_src/](3rd_src/) and [WebKitLibraries/](WebKitLibraries/) | Third-party code and older build dependencies |
| [Document/](Document/) and [ChangeLog.md](ChangeLog.md) | Historical material, including the [archived README](Document/README-legacy.md) |

## Credits and licensing

WKE was originally developed by BlzFans. This repository maintains the cexer branch of that work. The [WKE header](wke/wke.h) identifies the license as LGPL without specifying a version. WebKit and third-party files retain their own notices. Review the [license index](LICENSES.md) and corresponding source requirements before redistribution.
