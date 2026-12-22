"""Build the WKE bilingual manual from UTF-8 Markdown and the packaged C header."""
from pathlib import Path
from html import escape
import re
import shutil

site = Path(__file__).resolve().parent
root = site.parent
out = root / "build/handbook"
out.mkdir(exist_ok=True, parents=True)
repo = "https://github.com/cexer/wke"
code_url = repo + "/blob/master/"
header = "include/wke.h"
for file in ["site.js", "style.css"]:
    shutil.copyfile(site/file, out/file)
(out/".nojekyll").touch()
if not (out/"counter.png").is_file():
    raise SystemExit("Build examples/hello first, then run python site/capture.py")

pages = [
    ("index","Get started","快速开始"),
    ("windows","Windows & lifecycle","窗口与生命周期"),
    ("rendering","Painting & input","绘制与输入"),
    ("javascript","JavaScript bridge","JavaScript 通信"),
    ("build","Build & deploy","构建与分发"),
    ("api","C API reference","C 接口索引"),
]
# Groups follow declaration order in the shipped header. Every entry links to its line.
groups = {
    "wkeInitialize": ("Engine", "引擎初始化", "Initialize on the UI thread and finalize once after closing all views.", "在 UI 线程初始化，所有视图关闭后再清理引擎。"),
    "wkeCreateWebView": ("Views","网页视图","A web view needs a size and a host to present its pixels.","创建后给视图指定尺寸，由宿主显示其像素。"),
    "wkeAttachDevTools": ("DevTools","DevTools 调试","Attach on the UI thread. Send copies a UTF-8 JSON request. Handle asynchronous replies and debugger events in the callback. Only one target can attach at a time.","在 UI 线程连接调试目标。发送接口复制 UTF-8 JSON 请求，通过回调接收异步结果和事件。每个进程同时只连接一个目标。"),
    "wkeLoadURL": ("Navigation","加载与导航","Load trusted content. W variants accept wide strings. Wait for the appropriate callback.","只加载可信内容。W 后缀接受宽字符串，后续操作应等待对应回调。"),
    "wkeResize": ("Painting","尺寸与绘制","Use the view DC for GDI or a caller-owned buffer for pixels.","GDI 绘制可使用视图 DC，读取像素则使用自备缓冲区。"),
    "wkeCanGoBack": ("History & editing","历史与编辑","Check history before navigation. Editing commands act on the current selection.","导航前先检查历史，编辑命令作用于当前选区。"),
    "wkeGetCookieW": ("Page settings","页面设置","Configure cookies and media volume per view.","按视图设置 Cookie 和媒体音量。"),
    "wkeFireMouseEvent": ("Input","输入与焦点","Pass client coordinates and distinguish virtual keys from character input.","使用客户区坐标，区分虚拟键和字符消息。"),
    "wkeRunJS": ("Page execution","页面执行","Evaluate trusted code on the UI thread. Acquire a fresh execution state after navigation.","在 UI 线程运行可信代码，导航后重新获取执行状态。"),
    "wkeGetString": ("Strings","字符串","Copy borrowed text before returning from its callback.","回调返回前复制需要保留的借用文本。"),
    "wkeOnTitleChanged": ("Callbacks","事件回调","Keep the callback and its context alive while registered. A navigation callback returns false to reject a navigation.","注册期间保持回调及上下文有效。导航回调返回 false 可拒绝该次导航。"),
    "wkeCreateWebWindow": ("Native windows","原生窗口","Use this family with WKE-created native windows. A closing callback can veto a close request.","用于 WKE 创建的原生窗口。关闭回调可否决此次关闭请求。"),
    "wkeJSBindFunction": ("Bindings","函数绑定","Bind before creating the script context. Check argument count and types inside the callback.","脚本上下文创建前完成绑定，回调内检查参数数量和类型。"),
    "wkeJSIsNumber": ("Value checks","类型判断","Check the type before conversion. Explicitly handle null and undefined.","转换前检查类型，单独处理 null 和 undefined。"),
    "wkeJSToInt": ("Conversions","数值与文本转换","Copy temporary strings before the next conversion.","在下一次转换前复制临时字符串。"),
    "wkeJSInt": ("Value creation","创建值","Construct script values in the receiving context.","使用接收方脚本上下文创建值。"),
    "wkeJSObject": ("Objects","对象与属性","Object properties use string keys. Arrays use zero-based indices.","对象属性使用字符串键，数组索引从零开始。"),
    "wkeJSGlobalObject": ("Calls & lifetime","调用与生命周期","Call functions with typed values. Balance retained values with an explicit release.","调用函数时直接传值。持有的引用要配对释放。")
}
sections = {}
names = set()
for number,line in enumerate((root/header).read_text("utf8").splitlines(),1):
    match = re.match(r'^WKE_API\s+(.+?)\s+WKE_CALL\s+(wke\w+)(\(.*?\);)',line)
    if not match:
        continue
    result,name,params = match.groups()
    if name in groups:
        section = name
        sections[section] = []
    assert name not in names
    names.add(name)
    sections[section].append((name,number,result+" WKE_CALL "+name+re.sub(r'\s+',' ',params)))
assert len(names)==175 and sections.keys()==groups.keys()

def inline(value):
    value=escape(value, quote=False)
    value=re.sub(r'`([^`]+)`',r'<code>\1</code>',value)
    value=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',value)
    return re.sub(r'\[([^]]+)\]\(([^)]+)\)',lambda m:
        '<a href="'+escape(m[2],quote=True)+'">'+m[1]+'</a>',value)

def code(text,lang):
    return ('<div class="block"><div class="tools">'+escape(lang)+'<button>'+tr("Copy","复制")+
            '</button></div><pre>'+escape(text.strip())+'</pre></div>')

def markdown(text):
    blocks=[]
    for i,part in enumerate(text.split('~~~')):
        if i%2:
            lang,_,body=part.partition('\n')
            blocks.append(code(body,lang))
            continue
        for para in part.strip().split('\n\n'):
            if not para: continue
            if para.startswith('## '): blocks.append('<h2>'+inline(para[3:])+'</h2>')
            elif para.startswith('- '): blocks.append('<ul>'+''.join('<li>'+inline(l[2:])+'</li>' for l in para.splitlines())+'</ul>')
            else: blocks.append('<p>'+inline(para)+'</p>')
    return ''.join(blocks)

def reference():
    text = '<p class="lead">'+tr('Search all 175 exported functions by name, parameter or return type. Select a function to link directly to it.', '按名称、参数或返回类型搜索 175 个导出函数。点击函数名可直接定位。')+'</p>'
    text+='<input type="search" id="query" aria-label="'+tr('Filter functions','筛选函数')+'" placeholder="'+tr('Search the C header    /','搜索 C 接口    /')+'"><span class="group"><span id="matches">175</span> / 175</span>'
    for key,items in sections.items():
        text+=f'<section class="reference"><h2 id="group-{key}">{groups[key][zh]}</h2><p>{groups[key][2+zh]}</p>'
        for name,num,signature in items:
            text+=f'<article id="{name}"><a class="src" href="{code_url}{header}#L{num}">wke.h #{num} ↗</a><a class="api" href="#{name}">{name}</a><pre>{escape(signature)}</pre></article>'
        text+='</section>'
    return text

def start():
    readme=(root/tr("README.md","README.zh_CN.md")).read_text("utf8")
    snippet=readme.split("```c\n",1)[1].split("```",1)[0]
    text='<p class="lead">'+tr('Use HTML and JavaScript inside a native Windows application. Start with a popup, then move the same page into your existing Win32 window.', '用 HTML 和 JavaScript 构建 Windows 桌面界面。从独立弹窗开始，再把同一份页面嵌入现有 Win32 窗口。')+'</p>'
    text+=f'<div class="actions"><a href="{repo}#add-wke-to-your-application">'+tr('Win64 SDK','Win64 开发包')+' ↗</a><a href="api.html">'+tr('Browse 175 functions','浏览 175 个函数')+' →</a></div>'
    text+='<div class="gallery"><div class="skins">'
    skins=[('zionjs','Win98'),('zionjs-winxp','Windows XP'),('zionjs-default',tr('Modern','现代主题'))]
    for i,(_,label) in enumerate(skins):
        text+=f'<button type="button" aria-pressed="{str(i==0).lower()}">{label}</button>'
    text+='</div>'
    for i,(image,label) in enumerate(skins):
        hidden=' hidden' if i else ''
        text+=f'<a{hidden} href="{image}.png"><img width="1140" height="680" src="{image}.png" alt="ZionJS · {label}"></a>'
    text+='</div><p><a href="https://github.com/cexer/zionjs/blob/master/bin/tests/gallary.xml">'+tr('ZionJS component gallery','ZionJS 组件画廊')+'</a> · '+tr('One XML view, three WKE themes. Select the image to enlarge it.','同一份 XML，三种 WKE 主题。点击截图查看原图。')+'</p>'
    text+='<h2>'+tr('1. Build the counter','1. 编译计数器')+'</h2><p>'+tr('Clone the repository. In an x64 Native Tools Command Prompt for VS 2022, change to the repository root and run these commands.', '克隆仓库，在 VS 2022 的 x64 本机工具命令提示符中切换到根目录，运行以下命令。')+'</p>'
    text+='<div class="win"><img width="484" height="241" alt="'+tr('Counter after one click','点击一次后的计数器')+'" src="'+prefix+'counter.png"></div>'
    text+='<p>'+tr('The +1 button calls a function in C. The value on the right is the integer returned to JavaScript.', '点击 +1 会调用 C 函数，右侧的数字是原生函数返回给 JavaScript 的值。')+'</p>'
    text+=code('git -c core.autocrlf=false clone https://github.com/cexer/wke.git\ncd wke\nbuild.bat sdk\nbuild\\vs2022\\SDK\\hello.exe','bat')
    text+='<p><a href="'+code_url+'examples/hello/main.c">'+tr('Full C source','完整 C 源码')+' ↗</a></p>'
    text+='<h2>'+tr('2. Link your application','2. 接入应用')+'</h2>'+markdown(tr('Use `include/` for headers and `lib/` for libraries. Link `wke.lib` and copy `wke.dll` next to the executable. A compatible Microsoft Visual C++ x64 runtime is required.','头文件目录用 `include/`，库目录用 `lib/`。链接 `wke.lib`，把 `wke.dll` 放到可执行文件旁。运行环境需要兼容的微软 x64 Visual C++ 运行库。'))
    text+='<h2>'+tr('3. Open a window','3. 创建窗口')+'</h2>'+code(snippet,'c')
    text+=markdown(tr('Closing the popup destroys its view. The destroy callback signals the loop to return. Never release the same pointer twice.','关闭弹窗后视图随之销毁，销毁回调通知循环退出。不要重复释放指针。'))
    text+='<h2 id="projects">'+tr("Built with WKE","使用 WKE 的项目")+'</h2>'
    text+='<h3><a href="https://github.com/cexer/zionjs">ZionJS ↗</a></h3><p>'+tr(
        'ZionJS uses LuaJIT to turn XML templates into HTML. WKE renders the controls in the host process.',
        'ZionJS 用 LuaJIT 将 XML 模板编译成 HTML，由 WKE 在宿主进程内绘制控件。')+'</p>'
    text+='<h3><a href="https://github.com/cexer/ztrayit">ZTrayIt ↗</a></h3><p>'+tr(
        'ZTrayIt uses ZionJS and WKE for its settings window. Its native message loop handles tray icons and window management.',
        'ZTrayIt 用 ZionJS 和 WKE 构建设置窗口，原生消息循环负责托盘图标和窗口管理。')+' <a href="https://github.com/cexer/ztrayit/blob/master/bin/ui/app.xml">app.xml</a></p>'
    text+='<a class="project-shot" href="ztrayit.png"><img loading="lazy" src="ztrayit.png" alt="'+tr('ZTrayIt global settings','ZTrayIt 全局设置')+'" width="880" height="660"></a>'
    text+='<h2>'+tr('Compatibility','兼容性')+'</h2>'+markdown(tr('This is a single-process WebKit 98096 port. Use ES5, check CSS in the target DLL and load only trusted content. Do not expose native bindings to arbitrary web pages.','当前版本是单进程 WebKit 98096 移植版。脚本使用 ES5，CSS 请在目标 DLL 上实测。只加载可信内容，不向任意网页开放原生接口。'))
    return text

for zh in (0,1):
    def tr(en,cn):return cn if zh else en
    dest=out/tr('','zh')
    dest.mkdir(exist_ok=True)
    prefix=tr('','../')
    for i,row in enumerate(pages):
        key=row[0]
        label=row[zh+1]
        doc=root/'docs'/tr('en','zh_CN')/(key+'.md')
        if key=='index':
            title=tr('Build Windows desktop UIs','构建 Windows 桌面 UI')
            body=start()
        elif key=='api':
            title=label
            body=reference()
        else:
            line,_,content=doc.read_text('utf8').partition('\n')
            title=line.removeprefix('# ')
            body=markdown(content.replace('](rendering.md)','](rendering.html)').replace('](../../'+tr('README.md','README.zh_CN.md')+')','](index.html)'))
        nav='<b>'+tr('Handbook','使用指南')+'</b>'
        for entry in pages:
            state=' aria-current="page"' if key==entry[0] else ''
            nav+=f'<a{state} href="{entry[0]}.html">{entry[zh+1]}</a>'
        if key=='api':
            nav+='<b>'+tr('Function groups','接口分组')+'</b>'
            nav+=''.join(f'<a href="#group-{k}">{v[zh]}</a>' for k,v in groups.items())
        else:
            nav+='<b>'+tr('Examples','示例项目')+'</b>'+f'<a href="{repo}/tree/master/examples/hello">Counter ↗</a><a href="https://github.com/cexer/zionjs">ZionJS ↗</a><a href="https://github.com/cexer/ztrayit">ZTrayIt ↗</a>'
        prev=pages[i-1]
        nex=pages[(i+1)%len(pages)]
        left=f'<a href="{prev[0]}.html">← {prev[zh+1]}</a>' if i else '<span></span>'
        page=f"""<!doctype html>
<html lang="{tr('en','zh-CN')}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · WKE</title>
<link rel="stylesheet" href="{prefix}style.css"><script defer src="{prefix}site.js"></script></head>
<body><header>
<button id="menu" aria-label="{tr('Menu','目录')}" aria-expanded="false" aria-controls="side">☰</button>
<a class="logo" href="index.html"><svg viewBox="0 0 36 32" aria-hidden="true"><path fill="#076b5e" d="M0 3h8l5 16 5-11 5 11 5-16h8l-9 26h-7l-2-6-2 6H9Z"/></svg>WKE <span>1.3.1.5</span></a>
<a hreflang="{tr('zh-CN','en')}" href="{tr('zh/','../')}{key}.html">{tr('简体中文','English')}</a>
<a href="{repo}">GitHub ↗</a></header>
<div class="layout"><aside id="side"><nav>{nav}</nav></aside>
<main><div class="eyebrow">WIN64 &nbsp; / &nbsp; {label}</div><h1>{title}</h1>{body}
<footer>{left}<a href="{nex[0]}.html">{nex[zh+1]} →</a></footer>
<p class="footnote">WebKit 98096 · <a href="{code_url}LICENSES.md">{tr('Licenses','许可说明')}</a> · <a href="{code_url}{header}">wke.h</a></p>
</main></div></body></html>"""
        (dest/(key+'.html')).write_text(page,encoding='utf8')
print(f'{2*len(pages)} pages, {len(names)} public functions per language')
