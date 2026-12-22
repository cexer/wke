# Build and distribute

Choose the shortest path that fits your project. Most applications can use the Win64 SDK directly. Building the engine itself requires additional local inputs.

## Link an application

Run this command from the repository root in an x64 Native Tools Command Prompt. The build script creates the output directory and copies the DLL.

~~~bat
examples\hello\build.cmd
build\hello\hello.exe --test
dumpbin /headers bin\wke.dll
dumpbin /dependents bin\wke.dll
~~~

Look for machine 8664 and PE32+. The DLL file version is 1.3.1.5. The engine's wkeGetVersion reports only the major and minor version. Inspect the DLL that your process actually loads when diagnosing a mismatch.

## Rebuild the engine

Install VS 2022 with Desktop development with C++, a Windows SDK, Python 3.10+, CMake and Ninja. Provide the porting kit revision and offline source cache described in the [build recipe](https://github.com/cexer/wke/blob/master/tools/win64/README.md). A clone alone does not include these inputs.

~~~bat
set "WKE_PORT_KIT=C:\deps\port-kit"
set "WKE_DEPS=C:\deps\_deps"
build.bat
build\vs2022\Release\hello.exe --test
~~~

Replace the sample paths with your own. Open `vs2022/wke.sln` via `vs2022.bat` for the same build in Visual Studio. VS 2022 defaults to Release x64 for the engine and example. SDK x64 builds the example with the bundled `include`, `lib` and `bin` directories, just like `build.bat sdk`. VS 2008 and other legacy projects target 32-bit Windows only.

## Before shipping

Keep the host and WKE architecture consistent. Check the Visual C++ x64 runtime on a clean machine. Exercise navigation, resizing, input, rendering and shutdown. Review the [license and source index](https://github.com/cexer/wke/blob/master/LICENSES.md) for the shipped binary.
