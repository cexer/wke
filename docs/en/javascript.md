# JavaScript and C

Use one small callback for each capability. Treat page arguments as inputs to validate. A registered function is visible to subsequently created script contexts in the process.

## Call C from a page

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

The parameter count supplied at binding time describes the function. Check the actual arguments inside the callback. Use `JS_CALL` for script bindings and `WKE_CALL` for window and navigation callbacks.

## Call a page function

Define `window.showStatus` in the page. After the main document is ready, obtain its current execution state. Pass values directly instead of building a script string from data.

~~~c
wkeJSState* es = wkeGlobalExec(view);
wkeJSValue callback = wkeJSGetGlobal(es, "showStatus");
if (wkeJSIsFunction(es, callback)) {
    wkeJSValue args[] = { wkeJSString(es, "Saved") };
    wkeJSCallGlobal(es, callback, args, 1);
}
~~~

## Keep values alive

- A `wkeJSState*` belongs to a script context. Get a fresh state after navigation. Do not use it from a worker thread.
- Copy the result of `wkeJSToTempString` or its wide variant before making another conversion. The temporary buffer is reused.
- If a JS value must survive a callback, balance `wkeJSAddRef` with `wkeJSReleaseRef` before the owning context disappears. Never treat a numeric zero as a substitute for `wkeJSUndefined(es)`.

## Protect the host

Keep callbacks short. Hand expensive work to a worker and return the result on the UI thread. Use `wkeJSGetWebView` to identify the caller. A view can navigate, so its handle alone does not establish trust. Keep privileged bindings and arbitrary URLs in separate processes. The [counter example](https://github.com/cexer/wke/blob/master/examples/hello/main.c) exposes only a local increment operation.
