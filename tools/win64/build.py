"""Build the cexer WKE API for Win64 using a local WebKit portability kit."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
KIT_REV = "3d5dd6188d1e878be0fea120d7d40276585fbd95"


def patch(file, *pairs):
    data = file.read_bytes().replace(b"\r\n", b"\n")
    for before, after in pairs:
        if before not in data:
            raise ValueError(f"Unexpected source in {file}: {before!r}")
        data = data.replace(before, after)
    file.write_bytes(data)


def prepare(src, kit):
    if src.exists():
        raise FileExistsError(f"Use a fresh --build directory: {src}")
    rev = subprocess.check_output(["git", "-C", kit, "rev-parse", "HEAD"], text=True).strip()
    if rev != KIT_REV:
        raise ValueError(f"Expected WebKit porting kit {KIT_REV}, got {rev}")
    # Use only sources. The legacy 32-bit import libraries are not link inputs.
    ignore = shutil.ignore_patterns(".git", "*.pdb", "*.obj", "*.dll", "*.lib", "*.ilk", "__pycache__")
    for name in ["wke", "Source", "3rd_src", "WebKitLibraries"]:
        shutil.copytree(ROOT/name, src/name, ignore=ignore)
    for name in ["cmake", "3rd_src/icu", "Source/JavaScriptCore/codegen", "Source/WebCore/codegen"]:
        shutil.copytree(kit/name, src/name, dirs_exist_ok=True, ignore=ignore)
    overlay = (HERE/"overlay.txt").read_text().splitlines()
    for name in overlay + ["CMakeLists.txt", "tools/cc-shim.sh.in", "wke/wkeCurlCompat.cpp"]:
        (src/name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(kit/name, src/name)
    # Perl breaks a compiler path at spaces. Use the codegen shim even when
    # CMake already put an absolute compiler filename in CC.
    cmake = src/"CMakeLists.txt"
    text = cmake.read_text(encoding="utf8")
    text = re.sub(r'if\(NOT DEFINED ENV\{CC\}\)\s+set\(ENV\{CC\} "cc"\)\s+endif\(\)',
                  'set(ENV{CC} "cc")', text)
    # cexer/wke's CWebWindow functions use dynamic_cast even in Release.
    text += '\nif(MSVC)\n  target_compile_options(wke PRIVATE "$<$<COMPILE_LANGUAGE:CXX>:/GR>")\nendif()\n'
    cmake.write_bytes(text.encode("utf8"))
    for script in (src/"Source").glob("*/codegen/*.sh"):
        patch(script)
    patch(src/"Source/WebCore/platform/ColorData.gperf")

    # Keep the native WKE public interface, bindings, views and frame clients.
    patch(src/"wke/wke.cpp",
          (b'extern void __CFInitialize(void);', b'#pragma comment(lib, "imm32.lib")'),
          (b'    __CFInitialize();', b''),
          (b'    CoreFoundationDllMain(hModule, ul_reason_for_call, 0);', b''),
          (b'    _putenv("WEBKIT_IGNORE_SSL_ERRORS=1");', b''),
          (b'    _controlfp(_PC_53, _MCW_PC);', b'    // x64 uses SSE2, not x87.'))
    # SmartReplaceICU requires the Unicode set operations absent in the old stub.
    icu = src/"wke/icuWin.cpp"
    orig = icu.read_bytes().replace(b"\r\n", b"\n")
    port = (kit/"wke/icuWin.cpp").read_bytes().replace(b"\r\n", b"\n")
    start = port.rindex(b"/* ---", 0, port.index(b" * USet --"))
    end = b"ULocaleData*\nulocdata_open"
    icu.write_bytes(orig[:orig.index(b"void\nuset_close")] + port[start:port.index(end,start)] + orig[orig.index(end):])
    core = src/"Source/WebCore"
    patch(core/"platform/KURL.cpp", (b"bool KURL::setProtocol(", b"""#if !USE(CF)
String KURL::fileSystemPath() const
{
    if (!isValid() || !protocolIs("file"))
        return String();
    return path();
}
#endif
bool KURL::setProtocol("""))
    patch(core/"css/CSSParser.cpp", (b"extern int cssyyparse(void* parser);", b"extern int cssyyparse(WebCore::CSSParser* parser);"))
    patch(core/"xml/XPathParser.cpp", (b"int xpathyyparse(void*);", b"int xpathyyparse(WebCore::XPath::Parser*);"),
          (b"= xpathyyparse(this);", b"= ::xpathyyparse(this);"))
    for name in ["dom/Document.cpp", "platform/graphics/SegmentedFontData.cpp"]:
        file = core/name
        file.write_bytes(re.sub(rb"(?m)(U16_NEXT\([^()\n]+\))(?=\r?$)", rb"\1;", file.read_bytes()))
    for name in ["SQLiteDatabase.cpp","SQLiteFileSystem.cpp"]:
        file = core/"platform/sql"/name
        file.write_bytes(file.read_bytes().replace(b'"PRIx64"', b'" PRIx64 "').replace(b'"PRId64"', b'" PRId64 "'))
    for rel in ["Source/WebCore/xml/XSLTExtensions.cpp", "3rd_src/libxml2/xpath.c",
                "3rd_src/libxslt/attrvt.c", "3rd_src/libxslt/preproc.c"]:
        file = src/rel
        file.write_bytes(('#line 1 "' + rel + '"\n').encode() + file.read_bytes().removeprefix(b"\xef\xbb\xbf"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True, help="WebKit porting kit checkout with msys/usr/bin")
    parser.add_argument("--deps", type=Path, required=True, help="Offline _deps with curl-src, libjpeg-src, sqlite3-src")
    parser.add_argument("--build",type=Path,default=ROOT/"build/x64")
    parser.add_argument("-j", type=int, default=16)
    args = parser.parse_args()
    kit = args.kit.resolve()
    build = args.build.resolve()
    build.mkdir(parents=True, exist_ok=True)
    src, out = build/"src", build/"out"
    unix = (kit/"msys/usr/bin").as_posix()
    ninja = shutil.which("ninja")
    if not ninja:
        vswhere = Path(os.environ["ProgramFiles(x86)"])/"Microsoft Visual Studio/Installer/vswhere.exe"
        vs = subprocess.check_output([str(vswhere),"-latest","-products","*","-property","installationPath"],text=True).strip()
        ninja = str(Path(vs)/"Common7/IDE/CommonExtensions/Microsoft/CMake/Ninja/ninja.exe")
    if not Path(ninja).is_file():
        raise FileNotFoundError(ninja)
    prepare(src,kit)
    cmd = ["cmake","-S",src,"-B",out,"-G","Ninja",f"-DCMAKE_MAKE_PROGRAM={Path(ninja).as_posix()}",
           "-DCMAKE_BUILD_TYPE=Release","-DWKE_MSVC_TARGET_ARCH=x64","-DWKE_WIN_FROM_SOURCE=ON",
           "-DFETCHCONTENT_FULLY_DISCONNECTED=ON",f"-DWKE_UNIX_BIN={unix}",f"-DWKE_CODEGEN_SHELL={unix}/bash.exe"]
    for name in ["libjpeg","curl","sqlite3"]:
        shutil.copytree(args.deps/(name+"-src"),build/name,ignore=shutil.ignore_patterns(".git"))
        cmd.append(f"-DFETCHCONTENT_SOURCE_DIR_{name.upper()}={(build/name).as_posix()}")
    def run(command,log):
        print("Running",command[0],"log:",log,flush=True)
        with log.open("wb") as f:
            subprocess.run(command,stdout=f,stderr=subprocess.STDOUT,check=True)
    run(cmd,build/"configure.log")
    generated = out/"obj/WebCore/DerivedSources"
    if not (generated/"ColorData.cpp").stat().st_size:
        raise RuntimeError("Empty ColorData.cpp. Check gperf in configure.log")
    for header in generated.glob("*.h"):
        dest=out/"include/WebCore"/header.name
        if not dest.exists():
            shutil.copyfile(header,dest)
    run([ninja,"-C",out,"-j",str(args.j),"-k","20","wke"],build/"compile.log")
    print(out/"wke.dll")


if __name__=="__main__":
    main()
