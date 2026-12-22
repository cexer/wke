#include <deque>
#include <WebCore/config.h>
#include <WebCore/InspectorController.h>
#include <wtf/text/CString.h>
#include "wkeWebView.h"
#include "wkeDevToolsClient.h"

namespace wke {

// This WebKit revision shares breakpoints and stepping state across all pages.
static DevToolsClient* activeClient;
static const UINT deliver = WM_APP + 1;
static const UINT finish = WM_APP + 2;

struct DevToolsClient::Session {
    HWND window;
    wkeDevToolsMessageCallback callback;
    void* opaque;
    bool extras, paused, closing, destroy;
    unsigned depth;
    std::deque<String> requests;
};

bool DevToolsClient::attach(wkeDevToolsMessageCallback callback, void* opaque)
{
    if (GetCurrentThreadId() != m_thread || !callback || activeClient) return false;
    WebCore::InspectorController* controller = m_view->page()->inspectorController();
    if (!controller || controller->hasFrontend()) return false;
    // The debugger pumps window messages inside its paused JS stack.
    HWND h = CreateWindowExW(0, L"STATIC", L"", 0, 0, 0, 0, 0, HWND_MESSAGE, 0, 0, 0);
    if (!h) return false;
    SetWindowLongPtrW(h, GWLP_USERDATA, reinterpret_cast<LONG_PTR>(this));
    if (!SetWindowLongPtrW(h, GWLP_WNDPROC, reinterpret_cast<LONG_PTR>(dispatch))) {
        DestroyWindow(h);
        return false;
    }
    WebCore::Settings* settings = m_view->page()->settings();
    m_session = new Session();
    m_session->window = h;
    m_session->callback = callback;
    m_session->opaque = opaque;
    m_session->extras = settings->developerExtrasEnabled();
    activeClient = this;
    settings->setDeveloperExtrasEnabled(true);
    controller->connectFrontend();
    return true;
}

bool DevToolsClient::send(const char* json)
{
    if (GetCurrentThreadId() != m_thread || !m_session || m_session->closing || !json || !*json)
        return false;
    String request = String::fromUTF8(json);
    if (request.isNull() || m_session->requests.size() >= 1024) return false;
    m_session->requests.push_back(request);
    if (PostMessageW(m_session->window, deliver, 0, 0)) return true;
    m_session->requests.pop_back();
    return false;
}

LRESULT CALLBACK DevToolsClient::dispatch(HWND h, UINT msg, WPARAM wp, LPARAM lp)
{
    DevToolsClient* client = reinterpret_cast<DevToolsClient*>(GetWindowLongPtrW(h, GWLP_USERDATA));
    if (!client || (msg != deliver && msg != finish)) return DefWindowProcW(h, msg, wp, lp);
    Session& s = *client->m_session;
    if (msg == finish) {
        // Do not tear down the dispatcher from inside a pause notification.
        // Resume first; the resumed event schedules cleanup after unwinding.
        if (s.paused) {
            client->m_view->page()->inspectorController()->dispatchMessageFromFrontend(
                "{\"id\":0,\"method\":\"Debugger.resume\"}");
        } else if (!s.depth) {
            CWebView* view = client->m_view;
            bool destroy = s.destroy;
            client->disconnect();
            if (destroy) wkeDestroyWebView(view);
        }
        return 0;
    }
    if (s.closing || s.requests.empty()) return 0;
    String request = s.requests.front();
    s.requests.pop_front();
    ++s.depth;
    client->m_view->page()->inspectorController()->dispatchMessageFromFrontend(request);
    if (!--s.depth && s.closing) PostMessageW(h, finish, 0, 0);
    return 0;
}

bool DevToolsClient::sendMessageToFrontend(const String& message)
{
    if (!m_session) return false;
    Session& s = *m_session;
    if (message.startsWith("{\"method\":\"Debugger.paused\"")) s.paused = true;
    if (message.startsWith("{\"method\":\"Debugger.resumed\"")) s.paused = false;
    if (!s.closing) {
        WTF::CString json = message.utf8();
        ++s.depth;
        s.callback(m_view, s.opaque, json.data());
        --s.depth;
    }
    if (s.closing && !s.depth && !s.paused) PostMessageW(s.window, finish, 0, 0);
    return true;
}

bool DevToolsClient::detach()
{
    if (GetCurrentThreadId() != m_thread || !m_session) return false;
    if (m_session->closing) return true;
    if (m_session->paused || m_session->depth) {
        if (!PostMessageW(m_session->window, finish, 0, 0)) return false;
        m_session->closing = true;
    } else disconnect();
    return true;
}

bool DevToolsClient::deferDestroy()
{
    if (!m_session || (!m_session->paused && !m_session->depth && !m_session->closing)) return false;
    m_session->destroy = true;
    detach();
    return true;
}

void DevToolsClient::disconnect()
{
    Session* s = m_session;
    m_session = 0;
    SetWindowLongPtrW(s->window, GWLP_USERDATA, 0);
    DestroyWindow(s->window);
    m_view->page()->inspectorController()->disconnectFrontend();
    m_view->page()->settings()->setDeveloperExtrasEnabled(s->extras);
    delete s;
    activeClient = 0;
}

void DevToolsClient::inspectorDestroyed()
{
    delete this;
}

}
