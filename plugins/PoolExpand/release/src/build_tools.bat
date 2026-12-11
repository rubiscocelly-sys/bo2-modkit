@echo off
rem Build the 32-bit helper tools.
setlocal
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not defined VCVARS if exist "%VSWHERE%" (
    for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VCVARS=%%i\VC\Auxiliary\Build\vcvars32.bat"
)
if not defined VCVARS if defined VSDEVCMD set "VCVARS=%VSDEVCMD%"
if not exist "%VCVARS%" (
    echo [tools] vcvars32.bat not found: %VCVARS%
    exit /b 1
)
call "%VCVARS%" >nul
if errorlevel 1 exit /b 1
set SRC=%~dp0
set OUT=%SRC%..\build
cl /nologo /O2 /MT /W3 "%SRC%modlist.cpp" /Fe:"%OUT%\modlist.exe" /Fo:"%OUT%\modlist.obj"
if errorlevel 1 exit /b 1
echo [tools] ok: %OUT%\modlist.exe
endlocal
