@echo off
rem Build poolexpand.dll (32-bit) with the installed Visual Studio x86 toolset.
rem No installer, no PATH changes outside this process.

setlocal
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not defined VCVARS if exist "%VSWHERE%" (
    for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VCVARS=%%i\VC\Auxiliary\Build\vcvars32.bat"
)
if not defined VCVARS if defined VSDEVCMD set "VCVARS=%VSDEVCMD%"
if not exist "%VCVARS%" (
    echo [build] vcvars32.bat not found: %VCVARS%
    exit /b 1
)
call "%VCVARS%" >nul
if errorlevel 1 (
    echo [build] vcvars32 failed
    exit /b 1
)

set SRC=%~dp0
set ROOT=%SRC%..
set OUT=%ROOT%\build
if not exist "%OUT%" mkdir "%OUT%"

cl /nologo /LD /O2 /GS- /MT /W3 /D_CRT_SECURE_NO_WARNINGS ^
   /Fe:"%OUT%\poolexpand.dll" ^
   /Fo:"%OUT%\poolexpand.obj" ^
   "%SRC%poolexpand.cpp" ^
   /link /MACHINE:X86 /SUBSYSTEM:WINDOWS /DEF:"%SRC%poolexpand.def"

if errorlevel 1 (
    echo [build] FAILED
    exit /b 1
)

copy /y "%ROOT%\poolexpand.ini" "%OUT%\poolexpand.ini" >nul
echo [build] ok: %OUT%\poolexpand.dll
echo [build] ini copied to %OUT%\poolexpand.ini
endlocal
