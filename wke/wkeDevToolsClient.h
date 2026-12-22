#pragma once

#include <WebCore/config.h>
#include <WebCore/InspectorClient.h>
#include "wke.h"

namespace wke {

class DevToolsClient : public WebCore::InspectorClient {
public:
    explicit DevToolsClient(CWebView* view) : m_view(view), m_thread(GetCurrentThreadId()), m_session(0) {}
    bool attach(wkeDevToolsMessageCallback, void*);
    bool send(const char*);
    bool detach();
    bool deferDestroy();

private:
    virtual void inspectorDestroyed() override;
    virtual bool sendMessageToFrontend(const String&) override;
    virtual void openInspectorFrontend(WebCore::InspectorController*) override {}
    virtual void highlight() override {}
    virtual void hideHighlight() override {}

    struct Session;
    static LRESULT CALLBACK dispatch(HWND, UINT, WPARAM, LPARAM);
    void disconnect();
    CWebView* m_view;
    DWORD m_thread;
    Session* m_session;
};

}
