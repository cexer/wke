# 构建与分发

多数应用直接使用 Win64 开发包即可。只有需要修改引擎时，才需要准备额外的本地构建依赖。

## 链接应用

在仓库根目录打开 x64 本机工具命令提示符。构建脚本会创建输出目录并复制 DLL。

~~~bat
examples\hello\build.cmd
build\hello\hello.exe --test
dumpbin /headers demo\libwke\x64\wke.dll
dumpbin /dependents demo\libwke\x64\wke.dll
~~~

确认输出包含 machine 8664 和 PE32+。DLL 文件版本为 1.2.1.4。wkeGetVersion 只报告主、次版本。排查版本不一致时要核对进程实际加载的 DLL。

## 编译内核

准备 VS 2022 的 C++ 桌面工具、Windows SDK、Python 3.10+、CMake 和 Ninja。按[构建说明](https://github.com/cexer/wke/blob/master/tools/win64/README.md)准备指定版本的移植工具及离线依赖源码。单独克隆仓库不包含这些外部输入。

~~~powershell
python -B tools/win64/build.py --kit $kit --deps $deps --build build/win64-release -j 20
~~~

使用新输出目录。代码生成出错看 configure.log，链接失败看 compile.log。构建完成后从 out 子目录取得 DLL 和导入库。早期 Visual Studio 工程使用另一套依赖。

## 分发前检查

确保应用和 WKE 位数一致，在干净机器验证 x64 Visual C++ 运行库，并实测导航、调整尺寸、输入、绘制和退出。按实际分发的二进制核对[许可与源码清单](https://github.com/cexer/wke/blob/master/LICENSES.md)。
