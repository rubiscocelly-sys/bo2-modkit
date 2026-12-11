// PoolExpand as a proxy DLL (faultrep.dll).
//
// t6mp.exe statically imports faultrep.dll (single export: ReportFault) and the
// Windows loader resolves that import before WinMain runs, i.e. before DB_Init
// (0x4174CA).  Putting this DLL in the game directory therefore gets our patch
// into the game process earlier than any plugin mechanism could.
//
// The real ReportFault is forwarded to the 32-bit system DLL, so crash
// reporting still works.
//
// Build: src\build_shim.bat  ->  build\faultrep.dll

#define POOLEXPAND_SHIM 1
#include "poolexpand.cpp"

typedef LONG (WINAPI *report_fault_fn)(void*, DWORD);

extern "C" LONG WINAPI ReportFault(void* exception_pointers, DWORD mode)
{
    static report_fault_fn real_fn = NULL;
    static int tried = 0;

    if (!tried) {
        tried = 1;
        {
            char sysdir[MAX_PATH];
            HMODULE m = NULL;
            if (GetSystemWow64DirectoryA(sysdir, MAX_PATH) || GetSystemDirectoryA(sysdir, MAX_PATH)) {
                char dllpath[MAX_PATH];
                snprintf(dllpath, sizeof(dllpath), "%s\\faultrep.dll", sysdir);
                m = LoadLibraryA(dllpath);
            }
            if (!m) m = LoadLibraryA("faultrep.dll");
            if (m) real_fn = (report_fault_fn)GetProcAddress(m, "ReportFault");
            if (!real_fn)
                log_line("shim: could not resolve the real ReportFault");
        }
    }
    if (real_fn) return real_fn(exception_pointers, mode);
    return 0;
}

#pragma comment(linker, "/EXPORT:ReportFault=_ReportFault@8")
