// PoolExpand_WT - Plutonium r5369 (t6mp LAN) V1 SDK plugin for weaptables relocation.
// Only relocates the 3 static [256] weapon dedup tables (27 table base refs)
// and their 3 counters (16 counter refs) to VirtualAlloc buffers [capacity],
// plus runs a strictly read-only weaplimit counter monitor thread.
// Does NOT touch image/material/xanim/xmodel/techset/entrypool (r5369 already
// expanded image=10752, material=9984, xanim=10400, xmodel=2800, entrypool).
// All comments are ASCII on purpose.

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <ctype.h>

#define PLUTONIUM_SDK_VERSION 1u
#include "untrusted/plutonium_sdk.hpp"

// ------------------------------------------------------------------ logging
static HMODULE g_self = NULL;
static char g_dll_dir[MAX_PATH];
static char g_logpath[MAX_PATH];

static void log_line(const char* fmt, ...)
{
    char msg[1024];
    va_list ap;
    int n;
    FILE* f;

    va_start(ap, fmt);
    n = _vsnprintf(msg, sizeof(msg) - 3, fmt, ap);
    va_end(ap);
    if (n < 0 || n >= (int)sizeof(msg) - 3) {
        n = (int)sizeof(msg) - 3;
    }
    msg[n] = '\r';
    msg[n + 1] = '\n';
    msg[n + 2] = 0;

    if (g_logpath[0]) {
        f = fopen(g_logpath, "ab");
        if (f) {
            fwrite(msg, 1, (size_t)n + 2, f);
            fclose(f);
            return;
        }
    }
    OutputDebugStringA(msg);
}

static void log_open(void)
{
    char dir[MAX_PATH];
    char* slash;

    g_dll_dir[0] = 0;
    g_logpath[0] = 0;
    if (!GetModuleFileNameA(g_self, dir, sizeof(dir))) return;
    slash = strrchr(dir, '\\');
    if (!slash) return;
    *(slash + 1) = 0;
    _snprintf(g_dll_dir, sizeof(g_dll_dir), "%s", dir);
    g_dll_dir[sizeof(g_dll_dir) - 1] = 0;

    _snprintf(g_logpath, sizeof(g_logpath), "%spoolexpand_wt.log", g_dll_dir);
    g_logpath[sizeof(g_logpath) - 1] = 0;

    {
        char old[MAX_PATH];
        _snprintf(old, sizeof(old), "%spoolexpand_wt.log.1", g_dll_dir);
        old[sizeof(old) - 1] = 0;
        CopyFileA(g_logpath, old, FALSE);
    }
    DeleteFileA(g_logpath);
}

// --------------------------------------------------------------- version / mode
static void log_host_version(void)
{
    char exe_path[MAX_PATH];
    DWORD dummy = 0;
    DWORD visz = 0;
    char ver_str[64] = "unknown";
    char rev_str[32] = "unknown";

    exe_path[0] = 0;
    if (GetModuleFileNameA(NULL, exe_path, sizeof(exe_path))) {
        visz = GetFileVersionInfoSizeA(exe_path, &dummy);
        if (visz > 0 && visz < 65536) {
            BYTE* buf = (BYTE*)HeapAlloc(GetProcessHeap(), 0, visz);
            if (buf) {
                if (GetFileVersionInfoA(exe_path, 0, visz, buf)) {
                    VS_FIXEDFILEINFO* ffi = NULL;
                    UINT flen = 0;
                    if (VerQueryValueA(buf, "\\", (LPVOID*)&ffi, &flen) && ffi && flen >= sizeof(VS_FIXEDFILEINFO)) {
                        _snprintf(ver_str, sizeof(ver_str), "%u.%u.%u.%u",
                                  (unsigned)HIWORD(ffi->dwFileVersionMS),
                                  (unsigned)LOWORD(ffi->dwFileVersionMS),
                                  (unsigned)HIWORD(ffi->dwFileVersionLS),
                                  (unsigned)LOWORD(ffi->dwFileVersionLS));
                        ver_str[sizeof(ver_str) - 1] = 0;
                    }
                }
                HeapFree(GetProcessHeap(), 0, buf);
            }
        }
    }

    // Try reading ..\info.json relative to plugins\ (without writing anything)
    if (g_dll_dir[0]) {
        char info_path[MAX_PATH];
        _snprintf(info_path, sizeof(info_path), "%s..\\info.json", g_dll_dir);
        info_path[sizeof(info_path) - 1] = 0;
        FILE* f = fopen(info_path, "rb");
        if (f) {
            char jbuf[512];
            size_t rd = fread(jbuf, 1, sizeof(jbuf) - 1, f);
            fclose(f);
            jbuf[rd] = 0;
            const char* key = strstr(jbuf, "\"revision\"");
            if (key) {
                const char* colon = strchr(key, ':');
                if (colon) {
                    const char* p = colon + 1;
                    while (*p && (*p == ' ' || *p == '\t')) p++;
                    if (isdigit((unsigned char)*p)) {
                        unsigned rev = 0;
                        if (sscanf(p, "%u", &rev) == 1) {
                            _snprintf(rev_str, sizeof(rev_str), "%u", rev);
                            rev_str[sizeof(rev_str) - 1] = 0;
                        }
                    }
                }
            }
        }
    }

    log_line("host: %s | file_version=%s | info.json revision=%s",
             exe_path[0] ? exe_path : "(unknown)", ver_str, rev_str);
}

enum DetectedMode {
    MODE_UNKNOWN = 0,
    MODE_T6MP,
    MODE_T6ZM,
    MODE_OTHER
};

static bool cmd_has_token_ci(const char* cmd, const char* tok)
{
    size_t tlen = strlen(tok);
    const char* p = cmd;
    while (*p) {
        if (_strnicmp(p, tok, tlen) == 0) {
            char before = (p == cmd) ? ' ' : p[-1];
            char after = p[tlen];
            bool ok_before = (before == ' ' || before == '\t' || before == '=' ||
                              before == '\\' || before == '/' || before == '"');
            bool ok_after = (after == 0 || after == ' ' || after == '\t' ||
                             after == '"' || after == '.');
            if (ok_before && ok_after) return true;
        }
        p++;
    }
    return false;
}

static DetectedMode detect_game_mode(void)
{
    const char* cmd = GetCommandLineA();
    if (!cmd) return MODE_UNKNOWN;
    if (cmd_has_token_ci(cmd, "t6zm")) return MODE_T6ZM;
    if (cmd_has_token_ci(cmd, "t6mp")) return MODE_T6MP;
    if (cmd_has_token_ci(cmd, "iw5mp") || cmd_has_token_ci(cmd, "iw5") ||
        cmd_has_token_ci(cmd, "t4mp") || cmd_has_token_ci(cmd, "t4zm") ||
        cmd_has_token_ci(cmd, "t5mp") || cmd_has_token_ci(cmd, "t5zm")) {
        return MODE_OTHER;
    }
    return MODE_UNKNOWN;
}

// ------------------------------------------------------------------- config
static int g_dry_run = 0;
static int g_weaptables_relocate = 1;
static uint32_t g_weaptables_capacity = 4096u;
static int g_weaplimit_monitor = 1;
static uint32_t g_weaplimit_interval_ms = 2000u;

static void read_ini(void)
{
    char path[MAX_PATH];
    if (!g_dll_dir[0]) return;
    _snprintf(path, sizeof(path), "%spoolexpand_wt.ini", g_dll_dir);
    path[sizeof(path) - 1] = 0;

    g_dry_run = (int)GetPrivateProfileIntA("general", "dry_run", 0, path);
    g_weaptables_relocate = (int)GetPrivateProfileIntA("weaptables", "relocate", 1, path);
    {
        int cap = (int)GetPrivateProfileIntA("weaptables", "capacity", 4096, path);
        if (cap < 512) cap = 512;
        if (cap > 16384) cap = 16384;
        g_weaptables_capacity = (uint32_t)cap;
    }
    g_weaplimit_monitor = (int)GetPrivateProfileIntA("weaplimit", "monitor", 1, path);
    {
        int iv = (int)GetPrivateProfileIntA("weaplimit", "interval_ms", 2000, path);
        if (iv < 250) iv = 250;
        if (iv > 60000) iv = 60000;
        g_weaplimit_interval_ms = (uint32_t)iv;
    }
}

// --------------------------------------------------------------- memory I/O
static bool weap_addr_readable(uint32_t va)
{
    MEMORY_BASIC_INFORMATION mbi;
    DWORD prot;
    if (VirtualQuery((LPCVOID)(uintptr_t)va, &mbi, sizeof(mbi)) != sizeof(mbi))
        return false;
    if (mbi.State != MEM_COMMIT) return false;
    prot = mbi.Protect;
    if (prot & (PAGE_GUARD | PAGE_NOACCESS)) return false;
    return (prot & (PAGE_READONLY | PAGE_READWRITE | PAGE_WRITECOPY |
                    PAGE_EXECUTE_READ | PAGE_EXECUTE_READWRITE |
                    PAGE_EXECUTE_WRITECOPY)) != 0;
}

static uint32_t rd32(uint32_t va)
{
    return *(const uint32_t*)(uintptr_t)va;
}

static bool write_mem(uint32_t va, const uint8_t* buf, int n)
{
    DWORD old = 0;
    if (!VirtualProtect((LPVOID)(uintptr_t)va, (SIZE_T)n, PAGE_EXECUTE_READWRITE, &old))
        return false;
    memcpy((void*)(uintptr_t)va, buf, (size_t)n);
    VirtualProtect((LPVOID)(uintptr_t)va, (SIZE_T)n, old, &old);
    FlushInstructionCache(GetCurrentProcess(), (LPCVOID)(uintptr_t)va, (SIZE_T)n);
    return true;
}

// ------------------------------------------- weapon dedup tables & counters
// Three static 256-slot pointer dedup tables and their 3 counters in .data:
//   0x0324A158[256] (sharedAmmoCap, counter 0x0324AD58) - 9 table refs + 4 counter refs
//   0x0324A558[256] (ammo,          counter 0x0324A154) - 8 table refs + 7 counter refs
//   0x0324A958[256] (clip,          counter 0x0324A150) - 10 table refs + 5 counter refs
// Total patch sites: 27 table refs + 16 counter refs = 43 disp32 operands.
// Disp32 VA = file_offset + 0x00400C00 (.text VA=0x00401000, RawOff=0x000400).
#define WEAP_COUNT_VA     0x0324D990u
#define WEAP_CLIP_CNT_VA  0x0324A150u
#define WEAP_AMMO_CNT_VA  0x0324A154u
#define WEAP_SHCAP_CNT_VA 0x0324AD58u

#define WEAPTBL_SHCAP_OLD 0x0324A158u
#define WEAPTBL_AMMO_OLD  0x0324A558u
#define WEAPTBL_CLIP_OLD  0x0324A958u

static const uint32_t SHCAP_TABLE_REFS[] = {
    0x004CD421u, // off=0x0CC821 insn=0x004CD41E: mov edx, [eax*4+0x324a158]
    0x004CD4F2u, // off=0x0CC8F2 insn=0x004CD4EF: mov ecx, [eax*4+0x324a158]
    0x005C2538u, // off=0x1C1938 insn=0x005C2535: mov eax, [eax*4+0x324a158]
    0x00624D5Bu, // off=0x22415B insn=0x00624D58: mov edx, [esi*4+0x324a158]
    0x00624D85u, // off=0x224185 insn=0x00624D82: mov [esi*4+0x324a158], edi
    0x00624DA1u, // off=0x2241A1 insn=0x00624D9E: mov ecx, [esi*4+0x324a158]
    0x00624DDCu, // off=0x2241DC insn=0x00624DD9: mov edx, [esi*4+0x324a158]
    0x00624E05u, // off=0x224205 insn=0x00624E02: mov ecx, [esi*4+0x324a158]
    0x006BF99Au, // off=0x2BED9A insn=0x006BF998: mov [0x324a158], edx
};

static const uint32_t AMMO_TABLE_REFS[] = {
    0x00488873u, // off=0x087C73 insn=0x00488870: mov edx, [esi*4+0x324a558]
    0x004888C7u, // off=0x087CC7 insn=0x004888C4: cmp [eax*4+0x324a558], ecx
    0x004888D0u, // off=0x087CD0 insn=0x004888CD: mov [edi*4+0x324a558], ecx
    0x005E8D53u, // off=0x1E8153 insn=0x005E8D50: mov edx, [esi*4+0x324a558]
    0x005E8D9Fu, // off=0x1E819F insn=0x005E8D9C: cmp [eax*4+0x324a558], ebp
    0x005E8DF5u, // off=0x1E81F5 insn=0x005E8DF2: cmp [ecx*4+0x324a558], eax
    0x005E8E1Au, // off=0x1E821A insn=0x005E8E17: mov [edx*4+0x324a558], ebp
    0x006BF98Bu, // off=0x2BED8B insn=0x006BF98A: mov [0x324a558], eax
};

static const uint32_t CLIP_TABLE_REFS[] = {
    0x00486763u, // off=0x085B63 insn=0x00486760: mov eax, [esi*4+0x324a958]
    0x004867AFu, // off=0x085BAF insn=0x004867AC: cmp [eax*4+0x324a958], ebp
    0x004867B8u, // off=0x085BB8 insn=0x004867B5: mov [edi*4+0x324a958], ebp
    0x005252DAu, // off=0x1246DA insn=0x005252D7: cmp [edx*4+0x324a958], ecx
    0x005252E3u, // off=0x1246E3 insn=0x005252E0: mov [esi*4+0x324a958], ecx
    0x0052533Au, // off=0x12473A insn=0x00525337: cmp [edx*4+0x324a958], ecx
    0x00525343u, // off=0x124743 insn=0x00525340: mov [esi*4+0x324a958], ecx
    0x0052539Au, // off=0x12479A insn=0x00525397: cmp [edx*4+0x324a958], ecx
    0x005253A3u, // off=0x1247A3 insn=0x005253A0: mov [esi*4+0x324a958], ecx
    0x006BF9A5u, // off=0x2BEDA5 insn=0x006BF9A4: mov [0x324a958], eax
};

static const uint32_t SHCAP_CNT_REFS[] = {
    0x00624D4Cu, // off=0x22414C insn=0x00624D4A: cmp [0x324ad58], esi
    0x00624D76u, // off=0x224176 insn=0x00624D74: cmp esi, [0x324ad58]
    0x00624D7Eu, // off=0x22417E insn=0x00624D7C: inc dword ptr [0x324ad58]
    0x006BF9A0u, // off=0x2BEDA0 insn=0x006BF99E: mov [0x324ad58], ecx
};

static const uint32_t AMMO_CNT_REFS[] = {
    0x00488836u, // off=0x087C36 insn=0x00488834: mov edi, [0x324a154]
    0x004888F0u, // off=0x087CF0 insn=0x004888EE: mov [0x324a154], edi
    0x005E8D34u, // off=0x1E8134 insn=0x005E8D32: mov ebx, [0x324a154]
    0x005E8DEAu, // off=0x1E81EA insn=0x005E8DE8: mov edx, [0x324a154]
    0x005E8E13u, // off=0x1E8213 insn=0x005E8E11: mov edx, [0x324a154]
    0x005E8E27u, // off=0x1E8227 insn=0x005E8E25: mov [0x324a154], edx
    0x006BF994u, // off=0x2BED94 insn=0x006BF992: mov [0x324a154], ecx
};

static const uint32_t CLIP_CNT_REFS[] = {
    0x00486740u, // off=0x085B40 insn=0x0048673E: mov edi, [0x324a150]
    0x004867C5u, // off=0x085BC5 insn=0x004867C3: mov [0x324a150], edi
    0x00525284u, // off=0x124684 insn=0x00525282: mov esi, [0x324a150]
    0x005253C0u, // off=0x1247C0 insn=0x005253BE: mov [0x324a150], esi
    0x006BF9ABu, // off=0x2BEDAB insn=0x006BF9A9: mov [0x324a150], ecx
};

struct WeapTableSpec {
    const char* name;
    uint32_t old_table_base;
    uint32_t old_cnt_va;
    const uint32_t* table_refs;
    int n_table_refs;
    const uint32_t* cnt_refs;
    int n_cnt_refs;
};

static const WeapTableSpec g_specs[3] = {
    {
        "sharedcap", WEAPTBL_SHCAP_OLD, WEAP_SHCAP_CNT_VA,
        SHCAP_TABLE_REFS, (int)(sizeof(SHCAP_TABLE_REFS) / sizeof(SHCAP_TABLE_REFS[0])),
        SHCAP_CNT_REFS,   (int)(sizeof(SHCAP_CNT_REFS) / sizeof(SHCAP_CNT_REFS[0]))
    },
    {
        "ammo", WEAPTBL_AMMO_OLD, WEAP_AMMO_CNT_VA,
        AMMO_TABLE_REFS, (int)(sizeof(AMMO_TABLE_REFS) / sizeof(AMMO_TABLE_REFS[0])),
        AMMO_CNT_REFS,   (int)(sizeof(AMMO_CNT_REFS) / sizeof(AMMO_CNT_REFS[0]))
    },
    {
        "clip", WEAPTBL_CLIP_OLD, WEAP_CLIP_CNT_VA,
        CLIP_TABLE_REFS, (int)(sizeof(CLIP_TABLE_REFS) / sizeof(CLIP_TABLE_REFS[0])),
        CLIP_CNT_REFS,   (int)(sizeof(CLIP_CNT_REFS) / sizeof(CLIP_CNT_REFS[0]))
    },
};

struct PatchRecord {
    const char* kind;
    uint32_t va;
    uint32_t old_val;
    uint32_t new_val;
};

static int g_weaptables_active = 0;
static uint32_t g_weaptables_active_cap = 256u;
static uint32_t g_active_cnt_vas[3] = { WEAP_SHCAP_CNT_VA, WEAP_AMMO_CNT_VA, WEAP_CLIP_CNT_VA };
static uint32_t g_alloc_tables[3] = { 0, 0, 0 };
static uint32_t g_alloc_cnt_block = 0;

static void rollback_patches(const PatchRecord* recs, int count)
{
    int i;
    for (i = count - 1; i >= 0; i--) {
        if (!write_mem(recs[i].va, (const uint8_t*)&recs[i].old_val, 4)) {
            log_line("weaptables: ROLLBACK FAILED at %s VA=0x%08X", recs[i].kind, recs[i].va);
        }
    }
}

static void free_allocs(void)
{
    int t;
    for (t = 0; t < 3; t++) {
        if (g_alloc_tables[t]) {
            VirtualFree((LPVOID)(uintptr_t)g_alloc_tables[t], 0, MEM_RELEASE);
            g_alloc_tables[t] = 0;
        }
    }
    if (g_alloc_cnt_block) {
        VirtualFree((LPVOID)(uintptr_t)g_alloc_cnt_block, 0, MEM_RELEASE);
        g_alloc_cnt_block = 0;
    }
}

static void apply_weaptables(void)
{
    uint32_t cap;
    int t, i;
    PatchRecord plan[43];
    int nplan = 0;
    uint32_t new_tables[3] = { 0, 0, 0 };
    uint32_t new_cnt_vas[3] = { 0, 0, 0 };

    if (!g_weaptables_relocate) {
        log_line("weaptables: SKIPPED (relocate=0)");
        return;
    }

    cap = g_weaptables_capacity;
    log_line("weaptables: verifying 27 table refs + 16 counter refs = 43 sites (target capacity=%u)", cap);

    // Phase 1: Verify all 43 .text operands and all 6 .data pre-init states BEFORE any allocation/write.
    for (t = 0; t < 3; t++) {
        const WeapTableSpec* s = &g_specs[t];
        for (i = 0; i < s->n_table_refs; i++) {
            uint32_t va = s->table_refs[i];
            if (!weap_addr_readable(va) || !weap_addr_readable(va + 3u)) {
                log_line("ABORT: %s table ref[%d] 0x%08X is not readable (wrong exe / unmapped?)",
                         s->name, i + 1, va);
                return;
            }
            if (rd32(va) != s->old_table_base) {
                log_line("ABORT: %s table ref[%d] 0x%08X = 0x%08X, expected 0x%08X",
                         s->name, i + 1, va, rd32(va), s->old_table_base);
                return;
            }
        }
        for (i = 0; i < s->n_cnt_refs; i++) {
            uint32_t va = s->cnt_refs[i];
            if (!weap_addr_readable(va) || !weap_addr_readable(va + 3u)) {
                log_line("ABORT: %s counter ref[%d] 0x%08X is not readable (wrong exe / unmapped?)",
                         s->name, i + 1, va);
                return;
            }
            if (rd32(va) != s->old_cnt_va) {
                log_line("ABORT: %s counter ref[%d] 0x%08X = 0x%08X, expected 0x%08X",
                         s->name, i + 1, va, rd32(va), s->old_cnt_va);
                return;
            }
        }
        if (!weap_addr_readable(s->old_cnt_va) || !weap_addr_readable(s->old_cnt_va + 3u) ||
            !weap_addr_readable(s->old_table_base) || !weap_addr_readable(s->old_table_base + 3u)) {
            log_line("ABORT: %s data address 0x%08X/0x%08X not readable",
                     s->name, s->old_cnt_va, s->old_table_base);
            return;
        }
        if (rd32(s->old_cnt_va) != 0) {
            log_line("ABORT: %s counter 0x%08X is %u (expected 0, tables already initialized)",
                     s->name, s->old_cnt_va, rd32(s->old_cnt_va));
            return;
        }
        if (rd32(s->old_table_base) != 0) {
            log_line("ABORT: %s[0] at 0x%08X is 0x%08X (expected 0, tables already initialized)",
                     s->name, s->old_table_base, rd32(s->old_table_base));
            return;
        }
    }

    log_line("weaptables: pre-check OK (all 43 sites match t6mp stock disp32, tables uninitialized)");

    if (g_dry_run) {
        int idx = 0;
        for (t = 0; t < 3; t++) {
            const WeapTableSpec* s = &g_specs[t];
            for (i = 0; i < s->n_table_refs; i++) {
                idx++;
                log_line("  [%2d/43] %-9s tbl  VA=0x%08X orig=0x%08X VERIFIED (dry_run)",
                         idx, s->name, s->table_refs[i], s->old_table_base);
            }
            for (i = 0; i < s->n_cnt_refs; i++) {
                idx++;
                log_line("  [%2d/43] %-9s cnt  VA=0x%08X orig=0x%08X VERIFIED (dry_run)",
                         idx, s->name, s->cnt_refs[i], s->old_cnt_va);
            }
        }
        log_line("weaptables: SKIPPED (dry_run=1, verification ok, 0 bytes written)");
        return;
    }

    // Phase 2: Allocate zero-initialized buffers for 3 tables and 3 counters.
    for (t = 0; t < 3; t++) {
        new_tables[t] = (uint32_t)(uintptr_t)VirtualAlloc(NULL, cap * 4u,
                                                          MEM_COMMIT | MEM_RESERVE,
                                                          PAGE_READWRITE);
        if (!new_tables[t]) {
            DWORD err = GetLastError();
            int k;
            for (k = 0; k < t; k++) {
                if (new_tables[k]) VirtualFree((LPVOID)(uintptr_t)new_tables[k], 0, MEM_RELEASE);
            }
            log_line("ABORT: VirtualAlloc failed for %s table (%u bytes, err=%lu)",
                     g_specs[t].name, cap * 4u, err);
            return;
        }
    }

    g_alloc_cnt_block = (uint32_t)(uintptr_t)VirtualAlloc(NULL, 4096u,
                                                          MEM_COMMIT | MEM_RESERVE,
                                                          PAGE_READWRITE);
    if (!g_alloc_cnt_block) {
        DWORD err = GetLastError();
        for (t = 0; t < 3; t++) {
            VirtualFree((LPVOID)(uintptr_t)new_tables[t], 0, MEM_RELEASE);
        }
        log_line("ABORT: VirtualAlloc failed for counters block (err=%lu)", err);
        return;
    }

    for (t = 0; t < 3; t++) {
        g_alloc_tables[t] = new_tables[t];
        new_cnt_vas[t] = g_alloc_cnt_block + (uint32_t)(t * 16u);
    }

    // Build 43-entry patch plan
    for (t = 0; t < 3; t++) {
        const WeapTableSpec* s = &g_specs[t];
        for (i = 0; i < s->n_table_refs; i++) {
            plan[nplan].kind = (t == 0) ? "shcap_tbl" : (t == 1) ? "ammo_tbl" : "clip_tbl";
            plan[nplan].va = s->table_refs[i];
            plan[nplan].old_val = s->old_table_base;
            plan[nplan].new_val = new_tables[t];
            nplan++;
        }
        for (i = 0; i < s->n_cnt_refs; i++) {
            plan[nplan].kind = (t == 0) ? "shcap_cnt" : (t == 1) ? "ammo_cnt" : "clip_cnt";
            plan[nplan].va = s->cnt_refs[i];
            plan[nplan].old_val = s->old_cnt_va;
            plan[nplan].new_val = new_cnt_vas[t];
            nplan++;
        }
    }

    // Phase 3: Re-verify old value immediately before each write, write, and readback-verify.
    // Any failure rolls back all previously written sites and aborts cleanly.
    for (i = 0; i < nplan; i++) {
        uint32_t cur = rd32(plan[i].va);
        if (cur != plan[i].old_val) {
            log_line("ABORT: pre-write mismatch at [%d/43] %s VA=0x%08X (got 0x%08X, expected 0x%08X), rolling back %d writes",
                     i + 1, plan[i].kind, plan[i].va, cur, plan[i].old_val, i);
            rollback_patches(plan, i);
            free_allocs();
            return;
        }
        if (!write_mem(plan[i].va, (const uint8_t*)&plan[i].new_val, 4)) {
            log_line("ABORT: write_mem failed at [%d/43] %s VA=0x%08X (err=%lu), rolling back %d writes",
                     i + 1, plan[i].kind, plan[i].va, GetLastError(), i);
            rollback_patches(plan, i);
            free_allocs();
            return;
        }
        {
            uint32_t rb = rd32(plan[i].va);
            if (rb != plan[i].new_val) {
                log_line("ABORT: readback mismatch at [%d/43] %s VA=0x%08X (got 0x%08X, expected 0x%08X), rolling back %d writes",
                         i + 1, plan[i].kind, plan[i].va, rb, plan[i].new_val, i + 1);
                rollback_patches(plan, i + 1);
                free_allocs();
                return;
            }
        }
        log_line("  [%2d/43] %-9s VA=0x%08X 0x%08X -> 0x%08X OK",
                 i + 1, plan[i].kind, plan[i].va, plan[i].old_val, plan[i].new_val);
    }

    for (t = 0; t < 3; t++) {
        g_active_cnt_vas[t] = new_cnt_vas[t];
        log_line("weaptables: %-9s table 0x%08X -> 0x%08X (%d refs, cap=%u) | cnt 0x%08X -> 0x%08X (%d refs)",
                 g_specs[t].name,
                 g_specs[t].old_table_base, new_tables[t], g_specs[t].n_table_refs, cap,
                 g_specs[t].old_cnt_va, new_cnt_vas[t], g_specs[t].n_cnt_refs);
    }

    g_weaptables_active = 1;
    g_weaptables_active_cap = cap;
}

// ---------------------------------------------------- weapon limit monitor ---
// Strictly read-only background monitor for the 4 weapon counters.
// Does NOT write game memory, VirtualProtect, or hook.
static HANDLE g_stop_event = NULL;
static HANDLE g_monitor_thread = NULL;

static DWORD WINAPI weaplimit_monitor_thread(LPVOID param)
{
    int has_prev = 0;
    uint32_t prev_weap = 0, prev_clip = 0, prev_ammo = 0, prev_shcap = 0;
    uint32_t peak_weap = 0, peak_clip = 0, peak_ammo = 0, peak_shcap = 0;
    uint32_t tbl_cap  = g_weaptables_active ? g_weaptables_active_cap : 256u;
    uint32_t tbl_warn = g_weaptables_active ? ((tbl_cap * 9u) / 10u) : 240u;
    uint32_t shcap_cnt_va = g_active_cnt_vas[0];
    uint32_t ammo_cnt_va  = g_active_cnt_vas[1];
    uint32_t clip_cnt_va  = g_active_cnt_vas[2];
    (void)param;

    for (;;) {
        uint32_t raw_weap = 0, clip = 0, ammo = 0, shcap = 0;
        int ok = 0;

        if (weap_addr_readable(WEAP_COUNT_VA) &&
            weap_addr_readable(clip_cnt_va) &&
            weap_addr_readable(ammo_cnt_va) &&
            weap_addr_readable(shcap_cnt_va)) {
            __try {
                raw_weap = *(const volatile uint32_t*)(uintptr_t)WEAP_COUNT_VA;
                clip     = *(const volatile uint32_t*)(uintptr_t)clip_cnt_va;
                ammo     = *(const volatile uint32_t*)(uintptr_t)ammo_cnt_va;
                shcap    = *(const volatile uint32_t*)(uintptr_t)shcap_cnt_va;
                ok = 1;
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                ok = 0;
            }
        }

        if (ok) {
            uint32_t weap = (raw_weap == 0xFFFFFFFFu) ? 0u : (raw_weap + 1u);

            if (!has_prev ||
                weap != prev_weap || clip != prev_clip ||
                ammo != prev_ammo || shcap != prev_shcap) {
                int any_warn = (weap >= 240u || clip >= tbl_warn || ammo >= tbl_warn || shcap >= tbl_warn);
                int any_ovf  = (weap > 256u || clip > tbl_cap || ammo > tbl_cap || shcap > tbl_cap);
                int stomped  = (shcap > 0x10000u);

                log_line("weaplimit t=%lu weapons=%u/256 clip=%u/%u ammo=%u/%u sharedcap=%u/%u%s%s%s",
                         (unsigned long)GetTickCount(),
                         weap, clip, tbl_cap, ammo, tbl_cap, shcap, tbl_cap,
                         any_warn ? " WARN" : "",
                         any_ovf  ? " OVERFLOW" : "",
                         stomped  ? " STOMPED(sharedcap)" : "");

                if (has_prev &&
                    (weap < prev_weap || clip < prev_clip ||
                     ammo < prev_ammo || shcap < prev_shcap)) {
                    log_line("weaplimit peak weapons=%u clip=%u ammo=%u sharedcap=%u",
                             peak_weap, peak_clip, peak_ammo, peak_shcap);
                }

                if (!has_prev || weap > peak_weap)   peak_weap = weap;
                if (!has_prev || clip > peak_clip)   peak_clip = clip;
                if (!has_prev || ammo > peak_ammo)   peak_ammo = ammo;
                if (!has_prev || shcap > peak_shcap) peak_shcap = shcap;

                prev_weap = weap;
                prev_clip = clip;
                prev_ammo = ammo;
                prev_shcap = shcap;
                has_prev = 1;
            }
        }

        if (g_stop_event) {
            if (WaitForSingleObject(g_stop_event, g_weaplimit_interval_ms) == WAIT_OBJECT_0) {
                break;
            }
        } else {
            Sleep(g_weaplimit_interval_ms);
        }
    }
    return 0;
}

// ------------------------------------------------------------ plugin object
class PoolExpandWtPlugin final : public plutonium::sdk::plugin {
public:
    explicit PoolExpandWtPlugin(bool enabled) : enabled_(enabled) {}
    ~PoolExpandWtPlugin() override = default;

    const char* plugin_name() override
    {
        return "PoolExpand_WT: t6mp weaptables relocation [4096] + weaplimit monitor";
    }

    bool is_game_supported(plutonium::sdk::game game) override
    {
        return enabled_ && (game == plutonium::sdk::game::t6);
    }

    void on_startup(plutonium::sdk::iinterface* interface_ptr, plutonium::sdk::game game) override
    {
        (void)game;
        if (interface_ptr && interface_ptr->logging()) {
            if (!enabled_) {
                interface_ptr->logging()->info("[PoolExpand_WT] skipped (not t6mp)");
            } else if (g_weaptables_active) {
                char msg[160];
                _snprintf(msg, sizeof(msg),
                          "[PoolExpand_WT] weaptables active (capacity=%u, 43 refs patched)",
                          g_weaptables_active_cap);
                msg[sizeof(msg) - 1] = 0;
                interface_ptr->logging()->info(msg);
            } else {
                interface_ptr->logging()->warn("[PoolExpand_WT] weaptables inactive (see poolexpand_wt.log)");
            }
        }
    }

    void on_shutdown() override
    {
        if (g_stop_event) {
            SetEvent(g_stop_event);
        }
        if (g_monitor_thread) {
            WaitForSingleObject(g_monitor_thread, 1500);
            CloseHandle(g_monitor_thread);
            g_monitor_thread = NULL;
        }
        if (g_stop_event) {
            CloseHandle(g_stop_event);
            g_stop_event = NULL;
        }
        log_line("---- poolexpand_wt shutdown ----");
    }

private:
    bool enabled_;
};

static PoolExpandWtPlugin* g_plugin = NULL;

PLUTONIUM_API plutonium::sdk::plugin* PLUTONIUM_CALLBACK on_initialize(void)
{
    if (!g_plugin) {
        DetectedMode mode;
        bool allow_t6mp = false;

        log_line("---- poolexpand_wt start ----");
        log_host_version();

        mode = detect_game_mode();
        if (mode == MODE_T6ZM) {
            log_line("game_detect: t6zm detected -> SKIPPED (t6mp-only plugin)");
            g_plugin = new PoolExpandWtPlugin(false);
            return g_plugin;
        }
        if (mode == MODE_OTHER) {
            log_line("game_detect: non-t6 game detected -> SKIPPED (t6mp-only plugin)");
            g_plugin = new PoolExpandWtPlugin(false);
            return g_plugin;
        }
        log_line("game_detect: %s", (mode == MODE_T6MP) ? "t6mp" : "unknown (relying on 43-site t6mp verification)");
        allow_t6mp = true;

        read_ini();
        log_line("config: dry_run=%d relocate=%d capacity=%u monitor=%d interval_ms=%u",
                 g_dry_run, g_weaptables_relocate, g_weaptables_capacity,
                 g_weaplimit_monitor, g_weaplimit_interval_ms);

        apply_weaptables();
        log_line("weaptables status: %s (capacity=%u)",
                 g_weaptables_active ? "active" : "inactive",
                 g_weaptables_active ? g_weaptables_active_cap : 256u);

        if (g_weaplimit_monitor) {
            g_stop_event = CreateEventA(NULL, TRUE, FALSE, NULL);
            g_monitor_thread = CreateThread(NULL, 0, weaplimit_monitor_thread, NULL, 0, NULL);
            if (g_monitor_thread) {
                log_line("weaplimit monitor started (interval=%u ms, cnts=0x%08X/0x%08X/0x%08X)",
                         g_weaplimit_interval_ms,
                         g_active_cnt_vas[2], g_active_cnt_vas[1], g_active_cnt_vas[0]);
            } else {
                log_line("weaplimit monitor failed to start (err=%lu)", GetLastError());
            }
        } else {
            log_line("weaplimit monitor disabled");
        }

        g_plugin = new PoolExpandWtPlugin(allow_t6mp);
    }
    return g_plugin;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        char self[MAX_PATH];
        g_self = mod;
        DisableThreadLibraryCalls(mod);
        log_open();
        if (GetModuleFileNameA(mod, self, sizeof(self)))
            log_line("dll attached to pid %lu from %s", GetCurrentProcessId(), self);
        else
            log_line("dll attached to pid %lu (path unknown)", GetCurrentProcessId());
    }
    return TRUE;
}
