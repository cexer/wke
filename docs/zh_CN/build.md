# 构建与分发

多数应用直接使用 Win64 开发包即可。只有需要修改引擎时，才需要准备额外的本地构建依赖。

## 链接应用

在仓库根目录打开 x64 本机工具命令提示符。构建脚本会创建输出目录并复制 DLL。

~~~bat
examples\hello\build.cmd
build\hello\hello.exe --test
dumpbin /headers bin\wke.dll
dumpbin /dependents bin\wke.dll
~~~

确认输出包含 machine 8664 和 PE32+。DLL 文件版本为 1.2.1.5。wkeGetVersion 只报告主、次版本。排查版本不一致时要核对进程实际加载的 DLL。

## 编译内核

准备 VS 2022 的 C++ 桌面工具、Windows SDK、Python 3.10+、CMake 和 Ninja。按[构建说明](https://github.com/cexer/wke/blob/master/tools/win64/README.md)准备指定版本的移植工具及离线依赖源码。单独克隆仓库不包含这些外部输入。

~~~bat
set "WKE_PORT_KIT=C:\deps\port-kit"
set "WKE_DEPS=C:\deps\_deps"
build.bat
build\vs2022\Release\hello.exe --test
~~~

以上是示例路径。也可以运行 `vs2022.bat` 打开 `vs2022/wke.sln`。VS 2022 默认使用 Release x64，构建引擎和示例。SDK x64 只用仓库里的 `include`、`lib` 和 `bin` 构建示例，对应 `build.bat sdk`。VS 2008 等旧工程只有 32 位配置。

## 分发前检查

确保应用和 WKE 位数一致，在干净机器验证 x64 Visual C++ 运行库，并实测导航、调整尺寸、输入、绘制和退出。按实际分发的二进制核对[许可与源码清单](https://github.com/cexer/wke/blob/master/LICENSES.md)。
