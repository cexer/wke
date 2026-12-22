# WKE

[English](README.md) · [中文文档](https://cexer.github.io/wke/zh/) · [C 接口索引](https://cexer.github.io/wke/zh/api.html) · [Win64 开发包](include/wke.h)

WKE 用 HTML、CSS、JavaScript 和原生 C 接口构建 Windows 桌面 UI，默认目标为 x64。可以直接创建原生窗口，也可以让 WKE 在内存中绘制，再由已有的 Win32 窗口显示。JavaScript 和宿主在同一进程中运行，页面可以直接调用 C 函数并取得返回值。

[ZionJS 组件画廊](https://github.com/cexer/zionjs/blob/master/bin/tests/gallary.xml) 在 WKE 中用同一份 XML 展示三种主题。点击截图可查看原图。

[![ZionJS · Win98](https://cexer.github.io/zionjs/gallery/zh_CN/win98-gallery.png)](https://cexer.github.io/zionjs/gallery/zh_CN/win98-gallery.png)

| Windows XP · Luna | 现代主题 |
| --- | --- |
| [![ZionJS · Windows XP](https://cexer.github.io/zionjs/gallery/zh_CN/winxp-gallery.png)](https://cexer.github.io/zionjs/gallery/zh_CN/winxp-gallery.png) | [![ZionJS · 现代主题](https://cexer.github.io/zionjs/gallery/zh_CN/default-gallery.png)](https://cexer.github.io/zionjs/gallery/zh_CN/default-gallery.png) |

当前 x64 版本是 **1.3.1.5**，基于 WebKit 98096，适合本地工具、设置窗口和嵌入式面板。页面与宿主共享进程和权限。只加载可信内容，不向不可信页面开放原生接口。脚本建议使用 ES5，采用新 CSS 特性前先在实际内核上验证。

## 运行示例

[![WKE 的 Win64 计数器，点击后显示来自 C 的计数](https://cexer.github.io/wke/counter.png)](examples/hello/main.c)

安装 VS 2022 的 C++ 桌面开发工具和 Windows SDK。在仓库根目录使用自带的 64 位开发包编译计数器。

```bat
build.bat sdk
build\vs2022\SDK\hello.exe
```

点击 **+1**，页面调用 C 函数并显示返回的整数。运行 `build\vs2022\SDK\hello.exe --test` 可以自测。程序会触发页面按钮、关闭窗口，成功时退出码为 0。[查看计数器完整源码](examples/hello/main.c)。

## 从源码构建 x64

使用 VS 2022 的 C++ 桌面开发工具和 Windows SDK。克隆时保留源码换行符，建议执行 `git -c core.autocrlf=false clone https://github.com/cexer/wke.git`。

1. 安装 Python 3.10+、CMake 和 Ninja。按[离线构建说明](tools/win64/README.md)准备移植工具和依赖源码，设置 `WKE_PORT_KIT` 和 `WKE_DEPS`。仅编译上面的示例可跳过这一步。
2. 在仓库根目录运行 `build.bat`，或双击 `vs2022.bat` 打开 [wke.sln](vs2022/wke.sln)，选择 **Release | x64** 并生成解决方案。工程会先编译 WebCore 等依赖，再链接 WKE 和示例。
3. 产物位于 `build\vs2022\Release\`。运行 `build\vs2022\Release\hello.exe --test` 检查 JS 回调和退出。

VS 2008 等旧工程只提供 **32 位 Win32** 配置。维护旧版时运行 `vs2008.bat`，先生成 WebCore，再生成 wke。旧版文件保留在 `demo/bin` 和 `demo/libwke`。

## 接入现有项目

1. 从 [include](include/) 引入 `wke.h`，链接 [lib/wke.lib](lib/wke.lib)。
2. 将 `wke.dll` 放到 EXE 旁。目标机器需要兼容的 x64 Microsoft Visual C++ 运行库。头文件、导入库和 DLL 应当来自同一版本。
3. 在 UI 线程初始化 WKE，创建窗口并加载内容。消息循环结束且所有视图销毁后，再清理引擎。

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

关闭这个弹窗时，WKE 会销毁关联的视图。回调在 UI 线程投递 `WM_QUIT`，不要再次销毁同一个指针。

## 调试 WebView 中的 JavaScript

在 SDK 根目录使用 64 位 Python 运行[离屏计数器示例](examples/devtools/index.html)。

    python examples/devtools/test.py

在 UI 线程调用 `wkeAttachDevTools(view, callback, opaque)` 连接目标，通过 `wkeSendToDevTools` 发送 UTF-8 JSON，例如 `{"id":1,"method":"Debugger.enable"}`。返回成功表示请求已入队。持续处理 Windows 消息，按 id 匹配回复。若要在首屏脚本中断下，等断点注册成功后再加载页面。回调中的字符串仅在本次调用期间有效。

[测试客户端](examples/devtools/test.py) 演示行断点、读取局部变量、单步进入和跳出函数以及核对 DOM。协议行号从 0 开始。每个进程同时只连接一个目标。仅接入可信调试客户端，避免在回调里同步等待。暂停请求需要 UI 线程处理消息。调用 `wkeDetachDevTools` 会停止回调并恢复执行，在暂停或回调期间调用时延后清理。

## 选择接入方式

| 目标 | 入口 | 宿主负责 |
| --- | --- | --- |
| 独立 HTML 窗口 | [wkeCreateWebWindow](https://cexer.github.io/wke/zh/windows.html) | 注册窗口回调，决定程序何时退出 |
| 在现有 HWND 中嵌入界面 | [wkeCreateWebView](https://cexer.github.io/wke/zh/rendering.html) | 同步尺寸、转发输入、请求重绘并显示结果 |
| 页面与宿主交互 | [wkeJSBindFunction](https://cexer.github.io/wke/zh/javascript.html) | 校验参数，限制可调用宿主能力的页面 |

嵌入模式下，首次出现待绘制区域时，WKE 通过 `wkeOnRepaintRequested` 通知宿主。回调里请求重绘，让 Windows 合并多次更新。在 `WM_PAINT` 中调用 `wkeRepaintIfNeeded`，从 `wkeGetViewDC` 取得绘制结果并复制到窗口。详见[绘制与输入](https://cexer.github.io/wke/zh/rendering.html)。

## 使用 WKE 的项目

### [ZionJS](https://github.com/cexer/zionjs)

ZionJS 用 LuaJIT 把 XML 组件模板编译为 HTML，交给 WKE 在进程内绘制。

### [ZTrayIt](https://github.com/cexer/ztrayit)

ZTrayIt 用 ZionJS 和 WKE 构建[设置窗口](https://github.com/cexer/ztrayit/blob/master/bin/ui/app.xml)。原生程序保留自己的消息循环，管理托盘图标和窗口。

[![ZTrayIt 全局设置](https://cexer.github.io/wke/zh/ztrayit.png)](https://cexer.github.io/wke/zh/ztrayit.png)

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| [bin/](bin/) · [include/](include/) · [lib/](lib/) | 默认 x64 动态库、头文件和导入库 |
| [vs2022/](vs2022/) | 64 位解决方案和工程 |
| [wke/](wke/) | C 接口、视图、原生窗口和 JavaScript 绑定 |
| [Source/](Source/) | WebCore 和 JavaScriptCore |
| [tools/win64/](tools/win64/) | x64 离线构建脚本和外部依赖说明 |
| [examples/hello/](examples/hello/) | 可直接编译的 C 示例，含原生回调 |
| [3rd_src/](3rd_src/) 和 [WebKitLibraries/](WebKitLibraries/) | 第三方源码和旧工程依赖 |
| [Document/](Document/) 和 [ChangeLog.md](ChangeLog.md) | 历史资料，含[旧版 README](Document/README-legacy.md) |

## 致谢与许可

WKE 最初由 BlzFans 开发，本仓库继续维护 cexer 分支。[原始头文件](wke/wke.h) 声明 LGPL，未指定版本。WebKit 和其他第三方代码沿用各自许可。再分发前请查阅[许可索引](LICENSES.md)，并核对对应源码要求。
