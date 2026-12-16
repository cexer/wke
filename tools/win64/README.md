# Windows x64 Release

This is an offline port recipe for the cexer branch (WebKit 98096, DLL file version 1.2.1.3). It leaves the original Win32 solutions, libraries and demo executables in place.

Run from the WKE checkout with Python 3.10+, VS 2022 C++ tools, Windows SDK, Ninja and CMake. Pass the local Windows WebKit porting kit checkout at revision `3d5dd6188d1e878be0fea120d7d40276585fbd95` and its populated CMake _deps folder. The kit must include msys/usr/bin. The dependency cache must contain libjpeg-src, curl-src and sqlite3-src.

~~~powershell
python -B tools/win64/build.py --kit $kit --deps $deps --build build/win64-release -j 20
~~~

Choose a fresh build directory for each clean build. Inspect configure.log and compile.log under it. The results are out/wke.dll and out/wke.lib. Use the same architecture for the host and the DLL. The VS 2008 demo remains 32-bit.

## Source boundary

The recipe stages the current WKE, JavaScriptCore and WebCore trees. It applies the explicit portability files in overlay.txt, uses the kit's CMake and code generators, ICU headers, Unicode-set implementation, pthread shim and curl adapter, then builds the third-party sources locally. No prebuilt WebKit or WKE library is linked. It preserves cexer's WKE view, window, JS binding and frame loader implementations. Changes are staged outside the original tree, including the CF-free and modern Bison fixes. The DLL uses the MSVC runtime and does not require a separate ICU DLL.

Use the matching import library and header. In particular, this interface uses wkeInitialize, wkeGetVersion, wkeOnURLChanged, wkeFireMouseEvent and wkeJSParam. It cannot be substituted into an application linked against the older wkeInit/jsArg API without adapting that application. The SDK copy of wke.h is UTF-8 with C type guards.

The smoke tests target trusted, local, in-memory desktop UI. They do not establish compatibility with modern web sites or complete parity with the legacy 32-bit plugin and network stack. Preserve the third-party notices when redistributing.
