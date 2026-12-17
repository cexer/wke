# Build and distribute

Choose the shortest path that fits your project. Most applications can use the Win64 SDK directly. Building the engine itself requires additional local inputs.

## Link an application

Run this command from the repository root in an x64 Native Tools Command Prompt. The build script creates the output directory and copies the DLL.

~~~bat
examples\hello\build.cmd
build\hello\hello.exe --test
dumpbin /headers demo\libwke\x64\wke.dll
dumpbin /dependents demo\libwke\x64\wke.dll
~~~

Look for machine 8664 and PE32+. The DLL file version is 1.2.1.4. The engine's wkeGetVersion reports only the major and minor version. Inspect the DLL that your process actually loads when diagnosing a mismatch.

## Rebuild the engine

Install VS 2022 with Desktop development with C++, a Windows SDK, Python 3.10+, CMake and Ninja. Provide the porting kit revision and offline source cache described in the [build recipe](https://github.com/cexer/wke/blob/master/tools/win64/README.md). A clone alone does not include these inputs.

~~~powershell
python -B tools/win64/build.py --kit $kit --deps $deps --build build/win64-release -j 20
~~~

Use a fresh output directory. Inspect configure.log for code generation errors and compile.log for link errors. The new DLL and import library are in the out subdirectory. The historical Visual Studio solutions use different dependency sets.

## Before shipping

Keep the host and WKE architecture consistent. Check the Visual C++ x64 runtime on a clean machine. Exercise navigation, resizing, input, rendering and shutdown. Review the [license and source index](https://github.com/cexer/wke/blob/master/LICENSES.md) for the shipped binary.
