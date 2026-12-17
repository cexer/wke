# 将网页嵌入 Win32

应用保留自己的 HWND、窗口过程和退出策略，WKE 负责内存位图。ZionJS 和 ZTrayIt 都使用这条路径。

## 请求重绘

调用 `wkeCreateWebView` 创建视图。需要为原生焦点和对话框指定宿主时，使用 `wkeSetHostWindow`。加载 HTML 之前通过 `wkeResize` 设置客户区尺寸。注册一次 `wkeOnRepaintRequested(view, dirty, hwnd)`。如果已有待绘制内容，注册过程中就可能触发回调。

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

在 WM_PAINT 中调用 paint。视图从干净变为待绘制时发出通知，后续变化合并到这一帧。不要在通知中销毁视图或同步重入绘制。`wkeOnPaintUpdated` 在绘制之后触发，无法唤醒还在等待绘制首帧的宿主。

## 选择输出方式

- 普通窗口直接从 WKE 的内存 DC 复制无效区域。该 DC 归引擎所有，调用方不要释放。
- 需要读取像素时，给 `wkePaint2` 准备至少宽 × 高 × 4 字节的缓冲区，行跨度传宽 × 4。视图改变大小时同步调整缓冲区。
- 自己维护消息循环时，派发 UI 线程上所有窗口的消息，包括 WebKit 的隐藏计时器窗口。只处理可见 HWND 的消息可能导致计时器停摆。

## 转发输入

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

按下、松开、鼠标移出和右键菜单分别转发。拖动时捕获鼠标，松开时释放。焦点切换调用 `wkeSetFocus` 和 `wkeKillFocus`。虚拟键通过 `wkeFireKeyDownEvent` 和 `wkeFireKeyUpEvent` 传递，字符消息走 `wkeFireKeyPressEvent`。

## 缩放与清理

WM_SIZE 时用非零客户区尺寸更新视图。DPI 变化时将缩放系数设为窗口 DPI 除以 96，避免重复缩放鼠标坐标。销毁宿主前用 `wkeOnRepaintRequested(view, NULL, NULL)` 取消通知，再调用 `wkeDestroyWebView`。完整实现见 [ZionJS 宿主](https://github.com/cexer/zionjs/blob/master/src/wke_host.cpp)。
