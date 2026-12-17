"""Validate links, declarations, Win64 exports and the shared README example."""
from pathlib import Path
import html
import re
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
out=root/"build/handbook"
pages=list(out.rglob("*.html"))
assert len(pages)==12
for p in pages:
    doc=p.read_text("utf8")
    ids=re.findall(r' id="([^"]+)"',doc)
    assert len(set(ids))==len(ids),p
    for link in re.findall(r'(?:href|src)="([^"]+)"',doc):
        if link.startswith("https://"):
            continue
        target,_,anchor=link.partition("#")
        dest=p.parent/target if target else p
        assert dest.is_file(), (p,link)
        if anchor:
            assert f'id="{anchor}"' in dest.read_text("utf8"),(p,anchor)
for p in [root/"README.md",root/"README.zh_CN.md",root/"LICENSES.md",*root.glob("docs/*/*.md")]:
    for url in re.findall(r'\]\((.*?)\)',p.read_text("utf8")):
        if not url.startswith("https://"):
            assert (p.parent/url).exists(), (p,url)
example=(root/"README.md").read_text("utf8").split("\x60\x60\x60c\n")[1].split("\x60\x60\x60")[0]
assert example in (root/"README.zh_CN.md").read_text("utf8")
assert example.strip() in html.unescape((out/"index.html").read_text("utf8"))
print("12 pages and source links checked")
if sys.platform=="win32":
    sdk=root/"include"
    dump=subprocess.check_output(["dumpbin","/nologo","/exports",root/"bin/wke.dll"])
    exports=set(m.decode() for m in re.findall(rb'^\s+\d+\s+[0-9A-F]+\s+[0-9A-F]{8}\s+(\w+)',dump,re.M))
    for page in [out/"api.html",out/"zh/api.html"]:
        entries=set(re.findall(r'<article id="(wke\w+)"',page.read_text("utf8")))
        assert entries==exports, (entries-exports,exports-entries)
    print(len(exports),"exports match both indexes")
    temp=root/"build/readme-check"
    temp.mkdir(exist_ok=True)
    (temp/"example.c").write_text(example,"utf8")
    subprocess.run(["cl","/nologo","/utf-8","/TC","/std:c17","/I"+str(sdk),"example.c","/link",root/"lib/wke.lib","user32.lib"],cwd=temp,check=True)
    subprocess.run([root/"build/hello/hello.exe","--test"],cwd=temp,check=True,timeout=8)
    print("C example linked. Counter test passed.")
