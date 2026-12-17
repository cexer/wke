@echo off
setlocal
set "VS="
cd /d "%~dp0"
set "CONFIG=Release"
if /i "%~1"=="sdk" set "CONFIG=SDK"
if not "%~1"=="" if /i not "%~1"=="sdk" if /i not "%~1"=="release" (
  echo Usage: build.bat [release^|sdk]
  exit /b 2
)
pushd "%ProgramFiles(x86)%\Microsoft Visual Studio\Installer" || exit /b 1
for /f "usebackq delims=" %%V in (`vswhere.exe -latest -products * -version "[17.0,18.0)" -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%V"
popd
if not defined VS (
  echo Install Visual Studio 2022 with Desktop development with C++.
  exit /b 1
)
"%VS%\MSBuild\Current\Bin\MSBuild.exe" vs2022\wke.sln /nologo /m /v:m /p:Platform=x64 /p:Configuration=%CONFIG%
if errorlevel 1 exit /b 1
echo Built build\vs2022\%CONFIG%\hello.exe
