# WKE

[简体中文](README.zh_CN.md) · [Documentation](https://cexer.github.io/wke/) · [C API reference](https://cexer.github.io/wke/api.html) · [Win64 SDK](demo/libwke/x64/)

Embed WebKit in a Windows desktop program through a C API. WKE can create a native window or draw into a memory DC that your existing Win32 window displays. JavaScript runs in the host process, so a page can call a C function and use its return value immediately.

[![WKE Win64 counter showing the result of a JavaScript call to C](https://cexer.github.io/wke/counter.png)](examples/hello/main.c)

The current x64 build is **1.2.1.4**, based on WebKit 98096. Use it for trusted local interfaces, tools and panels. It shares the process and privileges of its host. Keep untrusted web content away from native bindings. Target ES5 and test CSS on this engine before depending on modern browser features.

## Run the example

Open an **x64 Native Tools Command Prompt for VS 2022** at the repository root. The [counter](examples/hello/main.c) uses the checked-in x64 SDK and has no network dependency.

```bat
examples\hello\build.cmd
build\hello\hello.exe
```

Click **+1**. JavaScript invokes a native callback and displays the integer it returns. For a self-test, run `build\hello\hello.exe --test`. It clicks the page button, closes the window and returns zero on success.

## Add WKE to your application

1. Add [demo/libwke/x64](demo/libwke/x64/) to the include and library paths. Include `wke.h` and link `wke.lib`.
2. Copy `wke.dll` beside the EXE. The target machine needs a compatible x64 Microsoft Visual C++ runtime. Keep the header, import library and DLL from the same build.
3. Initialize on the UI thread. Create a window, load the document and pump messages. Finalize after all views have been destroyed.

```c
#include "wke.h"

static bool done;

static void WKE_CALL closed(wkeWebView* view, void* context) {
    done = true;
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
    int result = wkeRunMessageLoop(&done);
    wkeFinalize();
    return result;
}
```

In this example closing the popup destroys its view. The callback sets the loop's exit flag. Do not destroy the same pointer again.

## Choose how to host the page

| If you need… | Start with | Your responsibility |
| --- | --- | --- |
| A standalone HTML window | [wkeCreateWebWindow](https://cexer.github.io/wke/windows.html) | Register callbacks and decide when the app exits |
| Content inside an existing HWND | [wkeCreateWebView](https://cexer.github.io/wke/rendering.html) | Resize, forward input, handle invalidation and paint |
| Commands shared with JavaScript | [wkeJSBindFunction](https://cexer.github.io/wke/javascript.html) | Validate arguments and control which pages can call the host |

An embedded view signals its first pending change with `wkeOnRepaintRequested`. Invalidate the host window there. In `WM_PAINT` call `wkeRepaintIfNeeded` and copy the result from `wkeGetViewDC`. Windows can merge multiple changes before painting. The [rendering guide](https://cexer.github.io/wke/rendering.html) shows the complete sequence.

[ZionJS](https://github.com/cexer/zionjs) builds XML components and LuaJIT templates on top of WKE. [ZTrayIt](https://github.com/cexer/ztrayit) shows how a tray application keeps its own message loop.

## Repository map

| Path | Purpose |
| --- | --- |
| [wke/](wke/) | C entry points, views, native windows and JavaScript bindings |
| [Source/](Source/) | WebCore and JavaScriptCore |
| [tools/win64/](tools/win64/) | Offline x64 build recipe and required external inputs |
| [examples/hello/](examples/hello/) | Minimal C application with a working native callback |
| [3rd_src/](3rd_src/) and [WebKitLibraries/](WebKitLibraries/) | Third-party code and older build dependencies |
| [Document/](Document/) and [ChangeLog.md](ChangeLog.md) | Historical material, including the [archived README](Document/README-legacy.md) |

The legacy VS 2005–2013 projects, `demo/bin` and the files directly inside `demo/libwke` belong to the old Win32 workflow. For x64 use the **x64 subdirectory**. [Building the engine](tools/win64/README.md) requires additional local sources. They are unnecessary for the example.

## Credits and licensing

WKE was originally developed by BlzFans. This repository maintains the cexer branch of that work. The [WKE header](wke/wke.h) identifies the license as LGPL without specifying a version. WebKit and third-party files retain their own notices. Review the [license index](LICENSES.md) and corresponding source requirements before redistribution.
