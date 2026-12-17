# JavaScript 与 C 通信

每项宿主能力用一个小回调暴露，进入回调后校验页面传入的参数。注册的函数会对进程中随后创建的脚本上下文可见。

## 页面调用 C

~~~c
static wkeJSValue JS_CALL twice(wkeJSState* es) {
    if (wkeJSParamCount(es) != 1 || wkeJSParamType(es, 0) != JSTYPE_NUMBER)
        return wkeJSUndefined(es);
    double n = wkeJSToDouble(es, wkeJSParam(es, 0));
    return wkeJSDouble(es, n * 2);
}

// After wkeInitialize, before creating the view:
wkeJSBindFunction("twice", twice, 1);
~~~

~~~js
document.getElementById("answer").textContent = twice(21);
~~~

绑定时传入的参数个数用于描述函数，回调仍需检查实际参数。脚本绑定使用 `JS_CALL`，原生窗口和导航回调使用 `WKE_CALL`。

## 调用页面函数

在页面中定义 `window.showStatus`。主文档就绪后取得当前执行状态，直接传值，避免把业务数据拼成脚本字符串。

~~~c
wkeJSState* es = wkeGlobalExec(view);
wkeJSValue callback = wkeJSGetGlobal(es, "showStatus");
if (wkeJSIsFunction(es, callback)) {
    wkeJSValue args[] = { wkeJSString(es, "Saved") };
    wkeJSCallGlobal(es, callback, args, 1);
}
~~~

## 管理对象寿命

- `wkeJSState*` 属于当前脚本上下文。导航后重新获取，不能拿到工作线程上使用。
- `wkeJSToTempString` 和宽字符版本使用可复用缓冲区。需要保留结果时，在下一次转换之前复制。
- 如果 JS 值需要跨回调保留，使用 `wkeJSAddRef`，并在对应上下文消失前用 `wkeJSReleaseRef` 释放。返回未定义值时调用 `wkeJSUndefined(es)`，不要用数字零代替。

## 保护宿主

回调应快速返回。耗时工作可以交给后台线程，结果回到 UI 线程再送入页面。通过 `wkeJSGetWebView` 可识别调用方，但同一视图可能导航到其他页面，不能仅凭句柄判断信任关系。特权绑定和任意外部网址应放在不同进程中。[计数器示例](https://github.com/cexer/wke/blob/master/examples/hello/main.c) 只暴露简单的递增操作。
