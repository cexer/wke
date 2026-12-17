@echo off
setlocal
set "VS="
cd /d "%~dp0"
pushd "%ProgramFiles(x86)%\Microsoft Visual Studio\Installer" || exit /b 1
for /f "usebackq delims=" %%V in (`vswhere.exe -latest -version "[17.0,18.0)" -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VS=%%V"
popd
if not exist "%VS%\Common7\IDE\devenv.exe" (
  echo Visual Studio 2022 IDE not found. Use build.bat with Build Tools.
  exit /b 1
)
"%VS%\Common7\IDE\devenv.exe" "%CD%\vs2022\wke.sln"
