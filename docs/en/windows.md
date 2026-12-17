# Windows and the message loop

A WKE window combines an HWND and a web view. An embedded view only supplies the drawing surface. Pick the owner before writing your loop.

## A standalone window

Use `wkeCreateWebWindow` with `WKE_WINDOW_TYPE_POPUP` for a normal top-level window. The name describes the WKE mode. The implementation uses WS_OVERLAPPEDWINDOW. The transparent variant creates a layered popup. A control needs a parent HWND.

~~~c
wkeWebView* view = wkeCreateWebWindow(
    WKE_WINDOW_TYPE_POPUP, NULL, 100, 100, 500, 280);
if (!view) return 1;
wkeSetWindowTitle(view, "Preview");
wkeLoadHTML(view, "<!doctype html><p>Ready</p>");
wkeShowWindow(view, true);
~~~

This fragment assumes initialization. The [first window](../../README.md) includes startup and shutdown. Use `wkeGetWindowHandle` only on a WKE-created window. A plain `wkeCreateWebView` does not supply a window.

## Loading is asynchronous

Register callbacks before starting navigation. Use `wkeOnDocumentReady` for DOM work. A subframe can notify too. Compare the frame state with the main-frame state before changing shared UI.

~~~c
static void WKE_CALL ready(wkeWebView* view, void* user,
                           const wkeDocumentReadyInfo* info) {
    if (info->frameJSState != info->mainFrameJSState) return;
    wkeRunJS(view, "document.body.className='ready'");
}
~~~

Use `wkeOnLoadingFinish` for success, failure or cancellation. A ready DOM does not guarantee that a frame has reached the screen. Copy any callback strings you need later.

## Closing and ownership

- `wkeOnWindowClosing` can veto closure by returning false. A tray application can hide the window and keep its loop running.
- `wkeOnWindowDestroy` is the end of ownership. Stop using the pointer and signal your loop. The wrapper releases the view during WM_DESTROY.
- For multiple windows, keep a live count and end the application only when the last intended window closes.

## Driving the loop

`wkeRunMessageLoop` services messages and scheduled repaint work. Use `wkeRunMessageLoop(NULL)` and post `WM_QUIT` when the last window closes. A clean idle view can sleep until a message arrives. Passing a live exit flag instead requests a check every 16 ms while idle. The Win64 loop processes bounded batches before checking the next repaint. If your program already dispatches Windows messages, use the [embedding path](rendering.md). Keep all UI work on the owning thread.
