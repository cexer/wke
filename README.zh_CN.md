# WKE

[English](README.md) · [中文文档](https://cexer.github.io/wke/zh/) · [C 接口索引](https://cexer.github.io/wke/zh/api.html) · [Win64 开发包](demo/libwke/x64/)

WKE 通过 C 接口把 WebKit 嵌入 Windows 桌面应用。可以直接创建原生窗口，也可以让 WKE 在内存中绘制，再由已有的 Win32 窗口显示。JavaScript 和宿主在同一进程中运行，页面可以直接调用 C 函数并取得返回值。

[![WKE 的 Win64 计数器，点击后显示来自 C 的计数](https://cexer.github.io/wke/counter.png)](examples/hello/main.c)

当前 x64 版本是 **1.2.1.4**，基于 WebKit 98096，适合本地工具、设置窗口和嵌入式面板。页面与宿主共享进程和权限。只加载可信内容，不向不可信页面开放原生接口。脚本建议使用 ES5，采用新 CSS 特性前先在实际内核上验证。

## 运行示例

在仓库根目录打开 **VS 2022 的 x64 本机工具命令提示符**。示例使用仓库自带的 x64 开发包，可离线编译运行。

```bat
examples\hello\build.cmd
build\hello\hello.exe
```

点击 **+1**，页面调用 C 函数并显示返回的整数。运行 `build\hello\hello.exe --test` 可以自测。程序会触发页面按钮、关闭窗口，成功时退出码为 0。[查看计数器完整源码](examples/hello/main.c)。

## 接入现有项目

1. 将 [demo/libwke/x64](demo/libwke/x64/) 加入头文件和库搜索路径，包含 `wke.h`，链接 `wke.lib`。
2. 将 `wke.dll` 放到 EXE 旁。目标机器需要兼容的 x64 Microsoft Visual C++ 运行库。头文件、导入库和 DLL 应当来自同一版本。
3. 在 UI 线程初始化 WKE，创建窗口并加载内容。消息循环结束且所有视图销毁后，再清理引擎。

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

关闭这个弹窗时，WKE 会销毁关联的视图。回调只设置退出标志，不要再次销毁同一个指针。

## 选择接入方式

| 目标 | 入口 | 宿主负责 |
| --- | --- | --- |
| 独立 HTML 窗口 | [wkeCreateWebWindow](https://cexer.github.io/wke/zh/windows.html) | 注册窗口回调，决定程序何时退出 |
| 在现有 HWND 中嵌入界面 | [wkeCreateWebView](https://cexer.github.io/wke/zh/rendering.html) | 同步尺寸、转发输入、请求重绘并显示结果 |
| 页面与宿主交互 | [wkeJSBindFunction](https://cexer.github.io/wke/zh/javascript.html) | 校验参数，限制可调用宿主能力的页面 |

嵌入模式下，首次出现待绘制区域时，WKE 通过 `wkeOnRepaintRequested` 通知宿主。回调里请求重绘，让 Windows 合并多次更新。在 `WM_PAINT` 中调用 `wkeRepaintIfNeeded`，从 `wkeGetViewDC` 取得绘制结果并复制到窗口。详见[绘制与输入](https://cexer.github.io/wke/zh/rendering.html)。

[ZionJS](https://github.com/cexer/zionjs) 在 WKE 上提供 XML 声明式组件和 LuaJIT 模板。[ZTrayIt](https://github.com/cexer/ztrayit) 展示了托盘程序如何保留自己的消息循环。

## 仓库结构

| 路径 | 内容 |
| --- | --- |
| [wke/](wke/) | C 接口、视图、原生窗口和 JavaScript 绑定 |
| [Source/](Source/) | WebCore 和 JavaScriptCore |
| [tools/win64/](tools/win64/) | x64 离线构建脚本和外部依赖说明 |
| [examples/hello/](examples/hello/) | 可直接编译的 C 示例，含原生回调 |
| [3rd_src/](3rd_src/) 和 [WebKitLibraries/](WebKitLibraries/) | 第三方源码和旧工程依赖 |
| [Document/](Document/) 和 [ChangeLog.md](ChangeLog.md) | 历史资料，含[旧版 README](Document/README-legacy.md) |

VS 2005–2013 工程、`demo/bin` 和 `demo/libwke` 直属文件属于早期 Win32 环境。64 位项目请明确使用 **x64 子目录**。[从源码构建引擎](tools/win64/README.md) 需要额外的本地依赖，运行计数器示例无需准备这些依赖。

## 致谢与许可

WKE 最初由 BlzFans 开发，本仓库继续维护 cexer 分支。[原始头文件](wke/wke.h) 声明 LGPL，未指定版本。WebKit 和其他第三方代码沿用各自许可。再分发前请查阅[许可索引](LICENSES.md)，并核对对应源码要求。
