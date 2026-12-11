@echo off
rem Build cardfix.dll (32-bit x86) with Visual Studio 2022. Output stays in this folder.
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
set ROOT=%~dp0
set SDK=%ROOT%..\..\PoolExpand\r5369_plugin
set OBJDIR=%ROOT%obj
if not exist "%OBJDIR%" mkdir "%OBJDIR%"
cl /nologo /LD /O2 /GS- /MT /EHsc /std:c++17 /W4 /D_CRT_SECURE_NO_WARNINGS ^
   /I"%SDK%" ^
   /Fe:"%ROOT%cardfix.dll" ^
   /Fo:"%OBJDIR%\cardfix.obj" ^
   "%ROOT%cardfix.cpp" ^
   /link /MACHINE:X86 /SUBSYSTEM:WINDOWS /DEF:"%ROOT%cardfix.def" ^
   /IMPLIB:"%OBJDIR%\cardfix.lib"
if errorlevel 1 (
    echo [build] FAILED
    exit /b 1
)
echo [build] ok: %ROOT%cardfix.dll
endlocal
