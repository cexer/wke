/* x64 Native Tools Command Prompt: examples\hello\build.cmd */
#include <windows.h>
#include <shellapi.h>
#include <string.h>
#include "wke.h"

static bool finished;
static int count;

static void WKE_CALL closed(wkeWebView* view, void* context)
{
    finished = true;
}

static wkeJSValue JS_CALL increment(wkeJSState* state)
{
    return wkeJSInt(state, ++count);
}

static void WKE_CALL verify(wkeWebView* view, void* context, const wkeDocumentReadyInfo* info)
{
    if (info->frameJSState != info->mainFrameJSState) return;
    wkeRunJS(view, "document.getElementById('add').click()");
    PostMessageW((HWND)context, WM_CLOSE, 0, 0);
}

static const char page[] =
    "<!doctype html><meta charset=utf-8><title>WKE / Counter</title>"
    "<style>body{margin:32px;background:#102a38;color:#f6fcfb;font:16px 'Segoe UI'}"
    "small{color:#85ebcd;font:bold 13px Consolas}h1{font-size:32px;margin:12px 0 24px}"
    "button{font:bold 16px 'Segoe UI';background:#85ebcd;color:#102a38;"
    "padding:9px 24px;border:0;border-radius:5px;cursor:pointer}"
    "button:active{background:white}span{margin-left:20px;color:#dfeef3}</style>"
    "<small>WKE &nbsp; / &nbsp; WIN64</small><h1>HTML meets C</h1>"
    "<button id='add' onclick='document.getElementById(\"value\").textContent=increment()'>+1</button>"
    "<span>Native count &nbsp; <b id='value'>0</b></span>";

int main(int argc, char** argv)
{
    int test = argc == 2 && strcmp(argv[1], "--test") == 0;
    wkeInitialize();
    wkeJSBindFunction("increment", increment, 0);
    wkeWebView* view = wkeCreateWebWindow(WKE_WINDOW_TYPE_POPUP, NULL, 0, 0, 500, 280);
    if (!view) {
        wkeFinalize();
        return 1;
    }
    HWND hwnd = (HWND)wkeGetWindowHandle(view);
    DragAcceptFiles(hwnd, FALSE);
    wkeOnWindowDestroy(view, closed, NULL);
    wkeSetWindowTitle(view, "WKE / Counter");
    if (test) wkeOnDocumentReady(view, verify, hwnd);
    wkeLoadHTML(view, page);
    wkeMoveToCenter(view);
    wkeShowWindow(view, true);
    int result = wkeRunMessageLoop(&finished);
    wkeFinalize();
    return test && (count != 1 || !finished) ? 2 : result;
}
