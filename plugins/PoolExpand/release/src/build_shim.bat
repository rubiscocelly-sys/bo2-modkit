@echo off
rem Build the faultrep.dll proxy (32-bit) that carries the pool patch.
setlocal
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not defined VCVARS if exist "%VSWHERE%" (
    for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "VCVARS=%%i\VC\Auxiliary\Build\vcvars32.bat"
)
if not defined VCVARS if defined VSDEVCMD set "VCVARS=%VSDEVCMD%"
if not exist "%VCVARS%" (
    echo [shim] vcvars32.bat not found
    exit /b 1
)
call "%VCVARS%" >nul
if errorlevel 1 exit /b 1

set SRC=%~dp0
set ROOT=%SRC%..
set OUT=%ROOT%\build
if not exist "%OUT%" mkdir "%OUT%"

cl /nologo /LD /O2 /GS- /MT /W3 /D_CRT_SECURE_NO_WARNINGS ^
   /Fe:"%OUT%\faultrep.dll" ^
   /Fo:"%OUT%\shim_faultrep.obj" ^
   "%SRC%shim_faultrep.cpp" ^
   /link /MACHINE:X86 /SUBSYSTEM:WINDOWS

if errorlevel 1 (
    echo [shim] FAILED
    exit /b 1
)
echo [shim] ok: %OUT%\faultrep.dll
endlocal
