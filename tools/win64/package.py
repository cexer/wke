"""Package the checked-in x64 SDK and verify its example outside the source tree."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys
import tempfile
import zipfile

root = Path(__file__).resolve().parents[2]
dist = root / "dist"
dist.mkdir(exist_ok=True)
version = subprocess.check_output([
    "powershell.exe", "-NoProfile", "-Command",
    "$v=(Get-Item bin/wke.dll).VersionInfo; "
    "'{0}.{1}.{2}.{3}' -f $v.FileMajorPart,$v.FileMinorPart,$v.FileBuildPart,$v.FilePrivatePart"
], cwd=root, text=True).strip()
if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", version):
    raise ValueError(version)
output = dist / f"WKE-{version}-x64.zip"
if output.exists():
    raise FileExistsError(output)
paths = ["bin/wke.dll", "lib/wke.lib", "include/wke.h", "examples/hello/main.c",
         "examples/hello/build.cmd", "examples/devtools/index.html", "examples/devtools/test.py", "README.md", "README.zh_CN.md", "LICENSES.md",
         "build.bat", "vs2022.bat", "vs2022/wke.sln", "vs2022/common.props",
         "vs2022/hello.vcxproj", "vs2022/WebCore.vcxproj", "vs2022/wke.vcxproj",
         "tools/win64/README.md"]
paths.extend(f.relative_to(root).as_posix() for f in sorted((root/"licenses").glob("*.txt")))
if "licenses/wke.LICENSE.txt" not in paths:
    raise ValueError("Missing WKE notice")
with tempfile.TemporaryDirectory(dir=dist) as tmp:
    stage = Path(tmp)
    sdk = stage/"sdk"
    for name in paths:
        target = sdk/name
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes((root/name).read_bytes())
    subprocess.run([str(sdk/"build.bat"),"sdk"],cwd=sdk,check=True,timeout=120)
    (sdk/"bin/hello.exe").write_bytes((sdk/"build/vs2022/SDK/hello.exe").read_bytes())
    (sdk/"START.txt").write_text(
        f"WKE {version} for Windows x64\n\n"
        "Install the Microsoft Visual C++ x64 runtime if needed.\n"
        "Run bin\\hello.exe or bin\\hello.exe --test from the extracted SDK.\n"
        "Rebuild the example with build.bat sdk (Visual Studio 2022, SDK | x64).\n"
        "The Release configuration for the engine requires the full source checkout\n"
        "and external build inputs described in tools/win64/README.md.\n"
        f"Source: https://github.com/cexer/wke/tree/v{version}\n"
        "Notices: licenses/ and LICENSES.md. Use trusted local UI only.\n", encoding="utf8")
    candidate = stage/output.name
    with zipfile.ZipFile(candidate,"w",zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(paths+["bin/hello.exe","START.txt"]):
            archive.write(sdk/name,name)
    extracted = stage/"verify"
    with zipfile.ZipFile(candidate) as archive:
        if archive.testzip() is not None:
            raise ValueError("Bad ZIP checksum")
        archive.extractall(extracted)
    subprocess.run([str(extracted/"bin/hello.exe"),"--test"],cwd=extracted,timeout=10,check=True)
    subprocess.run([sys.executable,"-B",str(extracted/"examples/devtools/test.py")],cwd=extracted,timeout=30,check=True)
    candidate.rename(output)
print(output,output.stat().st_size,hashlib.sha256(output.read_bytes()).hexdigest())
