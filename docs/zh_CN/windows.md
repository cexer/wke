# 窗口与消息循环

WKE 窗口同时拥有 HWND 和网页视图。嵌入模式只提供绘制表面。先确定谁拥有窗口，再决定谁维护消息循环。

## 创建独立窗口

创建普通顶层窗口时，向 `wkeCreateWebWindow` 传入 `WKE_WINDOW_TYPE_POPUP`。这个名字指 WKE 的窗口模式，实际使用 WS_OVERLAPPEDWINDOW 样式。透明模式会创建分层弹窗，控件模式需要父 HWND。

~~~c
wkeWebView* view = wkeCreateWebWindow(
    WKE_WINDOW_TYPE_POPUP, NULL, 100, 100, 500, 280);
if (!view) return 1;
wkeSetWindowTitle(view, "Preview");
wkeLoadHTML(view, "<!doctype html><p>Ready</p>");
wkeShowWindow(view, true);
~~~

这段代码假设已经初始化。完整启动和退出流程见[快速开始](../../README.zh_CN.md)。`wkeGetWindowHandle` 只用于 WKE 自己创建的窗口。通过 `wkeCreateWebView` 得到的普通视图没有独立窗口。

## 等待文档就绪

加载前注册回调。需要访问 DOM 时使用 `wkeOnDocumentReady`。子框架也可能触发通知，更新全局界面前要比较当前框架与主框架的脚本状态。

~~~c
static void WKE_CALL ready(wkeWebView* view, void* user,
                           const wkeDocumentReadyInfo* info) {
    if (info->frameJSState != info->mainFrameJSState) return;
    wkeRunJS(view, "document.body.className='ready'");
}
~~~

通过 `wkeOnLoadingFinish` 区分成功、失败和取消。DOM 已就绪不代表屏幕已经出现完整画面。回调字符串需要长期使用时应立即复制。

## 关闭与销毁

- `wkeOnWindowClosing` 返回 false 可阻止关闭。托盘程序可以在这里隐藏窗口并继续循环。
- `wkeOnWindowDestroy` 表示窗口生命周期结束。停止使用指针，并通知循环退出。窗口封装在 WM_DESTROY 期间释放视图。
- 多窗口应用建议维护存活计数，直到最后一个需要保留的窗口关闭再退出。

## 驱动消息循环

`wkeRunMessageLoop` 处理线程消息和计划重绘。推荐调用 `wkeRunMessageLoop(NULL)`，在最后一个窗口关闭时投递 `WM_QUIT`。没有待绘制内容时可阻塞等待消息。若传入退出标志，须在调用期间保持有效，空闲时每隔约 16 ms 检查一次。Win64 版本分批处理消息，再检查下一次重绘时间。如果应用已经有消息循环，可选择[嵌入模式](rendering.md)。所有 UI 操作应在创建视图的线程执行。
