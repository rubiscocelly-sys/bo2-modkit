// 32-bit module lister: prints every module of a pid with its full path.
// Build: build_tools.bat   Usage: modlist.exe <pid>

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <psapi.h>
#include <stdio.h>
#include <stdlib.h>

#pragma comment(lib, "psapi.lib")

int main(int argc, char** argv)
{
    DWORD pid;
    HANDLE h;
    HMODULE mods[1024];
    DWORD needed = 0, count = 0, i;
    char path[MAX_PATH];

    if (argc < 2) {
        printf("usage: modlist.exe <pid>\n");
        return 1;
    }
    pid = (DWORD)strtoul(argv[1], NULL, 0);

    h = OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, FALSE, pid);
    if (!h) {
        printf("OpenProcess failed: %lu\n", GetLastError());
        return 2;
    }
    if (!EnumProcessModules(h, mods, sizeof(mods), &needed)) {
        printf("EnumProcessModules failed: %lu\n", GetLastError());
        CloseHandle(h);
        return 3;
    }
    count = needed / sizeof(HMODULE);
    printf("pid %lu: %lu modules\n", pid, count);
    for (i = 0; i < count; i++) {
        path[0] = 0;
        if (GetModuleFileNameExA(h, mods[i], path, sizeof(path)))
            printf("  %08X  %s\n", (unsigned)(uintptr_t)mods[i], path);
        else
            printf("  %08X  <no path>\n", (unsigned)(uintptr_t)mods[i]);
    }
    CloseHandle(h);
    return 0;
}
