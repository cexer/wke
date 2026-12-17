@echo off
setlocal
cd /d "%~dp0..\.."
if not exist build\hello mkdir build\hello
if not defined VSCMD_ARG_TGT_ARCH (
  echo Run from the x64 Native Tools Command Prompt for VS 2022.
  exit /b 2
)
if /i not "%VSCMD_ARG_TGT_ARCH%"=="x64" exit /b 2
cl /nologo /utf-8 /TC /std:c17 /O2 /W3 /I demo\libwke\x64 examples\hello\main.c /Fobuild\hello\main.obj /Febuild\hello\hello.exe /link demo\libwke\x64\wke.lib user32.lib shell32.lib
if errorlevel 1 exit /b 1
copy /Y demo\libwke\x64\wke.dll build\hello\ >nul || exit /b 1
echo Built build\hello\hello.exe
