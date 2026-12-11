@echo off
rem Build botskill.dll (32-bit x86) with Visual Studio 2022 x86 toolset.
rem Output stays strictly in this plugin directory (never deploys to Plutonium/game).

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

set ROOT=%~dp0
set OBJDIR=%ROOT%obj
if not exist "%OBJDIR%" mkdir "%OBJDIR%"

cl /nologo /LD /O2 /GS- /MT /EHsc /std:c++17 /W4 /D_CRT_SECURE_NO_WARNINGS ^
   /I"%ROOT%." ^
   /Fe:"%ROOT%botskill.dll" ^
   /Fo:"%OBJDIR%\botskill.obj" ^
   "%ROOT%botskill.cpp" ^
   version.lib ^
   /link /MACHINE:X86 /SUBSYSTEM:WINDOWS /DEF:"%ROOT%botskill.def" ^
   /IMPLIB:"%OBJDIR%\botskill.lib"

if errorlevel 1 (
    echo [build] FAILED
    exit /b 1
)

echo [build] ok: %ROOT%botskill.dll
endlocal
