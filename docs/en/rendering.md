# Embed a view in Win32

Keep your HWND, window procedure and exit policy. Let WKE own the backing bitmap. This is the approach used by ZionJS and ZTrayIt.

## Request a paint

Create a view with `wkeCreateWebView`. Attach it to a live host with `wkeSetHostWindow` if native focus and dialogs need an owner. Set the client dimensions with `wkeResize` before loading HTML. Register `wkeOnRepaintRequested(view, dirty, hwnd)` once. The callback can run during registration when changes are already pending.

~~~c
static void WKE_CALL dirty(wkeWebView* view, void* context) {
    InvalidateRect((HWND)context, NULL, FALSE);
}

static void paint(HWND hwnd, wkeWebView* view) {
    PAINTSTRUCT ps;
    HDC dest = BeginPaint(hwnd, &ps);
    wkeRepaintIfNeeded(view);
    HDC src = (HDC)wkeGetViewDC(view);
    RECT r = ps.rcPaint;
    if (src && !IsRectEmpty(&r))
        BitBlt(dest, r.left, r.top, r.right-r.left, r.bottom-r.top,
               src, r.left, r.top, SRCCOPY);
    EndPaint(hwnd, &ps);
}
~~~

Call paint from WM_PAINT. The signal fires when the view first becomes dirty. Additional updates merge into that frame. Never destroy the view or synchronously reenter painting in this callback. `wkeOnPaintUpdated` fires after rendering and cannot wake a host waiting to draw its first frame.

## Choose a destination

- For a normal HWND, borrow the DC and blit the invalid region. Do not release the WKE-owned DC.
- For an image consumer, allocate at least width × height × 4 bytes and pass width × 4 as the pitch to `wkePaint2`. Resize the buffer with the view.
- For a custom loop, dispatch messages for every HWND on the UI thread, including WebKit's hidden timer window. A message filter restricted to your visible window can stall timers.

## Forward input

~~~c
// Inside the host window procedure. Include windowsx.h.
case WM_MOUSEMOVE:
    wkeFireMouseEvent(view, msg, GET_X_LPARAM(lp), GET_Y_LPARAM(lp),
                      (unsigned)wp);
    return 0;
case WM_MOUSEWHEEL: {
    POINT pt = {GET_X_LPARAM(lp), GET_Y_LPARAM(lp)};
    ScreenToClient(hwnd, &pt);
    wkeFireMouseWheelEvent(view, pt.x, pt.y,
        GET_WHEEL_DELTA_WPARAM(wp), LOWORD(wp));
    return 0;
}
~~~

Forward button down and up, mouse leave and context menu events separately. Capture during a drag and release on button-up. Use `wkeSetFocus` and `wkeKillFocus` for focus transitions. Send virtual keys through `wkeFireKeyDownEvent` and `wkeFireKeyUpEvent`, and character messages through `wkeFireKeyPressEvent`.

## Resize and teardown

On WM_SIZE, resize to the positive client dimensions. On a DPI change set the zoom factor from the window DPI divided by 96. Do not apply that scale twice to pointer coordinates. Before releasing the HWND, clear the repaint callback with `wkeOnRepaintRequested(view, NULL, NULL)`, then call `wkeDestroyWebView`. See the [ZionJS host](https://github.com/cexer/zionjs/blob/master/src/wke_host.cpp) for a complete implementation.
