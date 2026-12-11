// PoolExpand - expand the Black Ops 2 (T6) asset pools from a Plutonium plugin.
// All comments are ASCII on purpose.
//
// Design notes:
//  * The engine keeps parallel per-type tables, each 0xF0 bytes, indexed by
//    XAssetType * 4 (see patchlist.md):
//        DB_XAssetPoolSizes 0xD4AFD0  uint32 capacity
//        DB_XAssetPoolInit  0xD4B0C0  void (*init)(void* pool, uint32 size)
//        DB_XAssetPoolPtr   0xD4B390  void*  pool base
//  * DB_Init walks types 0..59, and for every non-null pool pointer calls
//    initFn(ptr, size).  initFn builds the free list: pool[0] is the head,
//    entry i lives at pool + off + i*stride and its first dword is the next
//    link.  So a new pool only needs the same initFn call.
//  * Three code sites address the old image pool by absolute address and must
//    be replaced in place:
//        0x4DEC10  returns 0x150E9E4 + i*0x50  (pool base + 4)
//        0x65AB90  returns 0x150EA08 + i*0x50  (pool base + 0x28)
//        0x5F2390  returns 5376                (pool capacity)
//    Both getters are exactly 16 bytes, which fits the replacement below, so
//    no trampoline and no dependency on this DLL staying loaded.
//  * Material registration has its own guard at 0x734B6C:
//        cmp eax, 0x1380 ; jne ok ; Com_Error("Too many unique materials ...")
//    Only the immediate has to change.
//  * xanim / xmodel / techset have no such hard coded accessor (checked by a
//    full .text immediate sweep), so resizing them needs the tables only.
//  * Everything is verified before anything is written.  One mismatch aborts
//    the whole patch set and only a log line is produced.

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>

// ---------------------------------------------------------------- constants
#define T_SIZE 0xD4AFD0u
#define T_INIT 0xD4B0C0u
#define T_PTR  0xD4B390u

#define IMG_STRIDE    0x50u
#define IMG_ENTRY_OFF 4u

#define GETTER_A_VA    0x4DEC10u   // image entry, field +0
#define GETTER_B_VA    0x65AB90u   // image entry, field +0x24
#define IMGSIZE_GET_VA 0x5F2390u   // returns the image pool capacity
#define MAT_GUARD_VA   0x734B6Cu   // cmp eax, 4992 ; Com_Error("Too many ...")

// ------------------------------------------------------------------ logging
static HMODULE g_self = NULL;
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
    if (n < 0) n = (int)sizeof(msg) - 3;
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

    if (!GetModuleFileNameA(g_self, dir, sizeof(dir))) return;
    slash = strrchr(dir, '\\');
    if (!slash) return;
    *(slash + 1) = 0;
    _snprintf(g_logpath, sizeof(g_logpath), "%spoolexpand.log", dir);
    g_logpath[sizeof(g_logpath) - 1] = 0;

    {
        char old[MAX_PATH];
        _snprintf(old, sizeof(old), "%spoolexpand.log.1", dir);
        old[sizeof(old) - 1] = 0;
        CopyFileA(g_logpath, old, FALSE);
    }
    DeleteFileA(g_logpath);
}

// ------------------------------------------------------------------- config
struct PoolCfg {
    int type;
    uint32_t off;
    uint32_t stride;
    uint32_t orig;
    const char* name;
    int mult;
    uint32_t abs_size;
    uint32_t new_size;
    uint32_t new_pool;
};

// order matters only for the log
static PoolCfg g_pools[] = {
    { 4, 4, 0x68, 5200, "xanim",    1, 0, 0, 0 },
    { 5, 4, 0xF8, 1400, "xmodel",   1, 0, 0, 0 },
    { 6, 8, 0x70, 4992, "material", 2, 0, 0, 0 },
    { 7, 4, 0x98, 2048, "techset",  1, 0, 0, 0 },
    { 8, 4, 0x50, 5376, "image",    2, 0, 0, 0 },
};
#define NPOOLS (int)(sizeof(g_pools) / sizeof(g_pools[0]))

static int g_dry_run = 0;
static int g_force = 0;
static int g_entry_mult = 1;
static uint32_t g_entry_abs = 65536u;
static int g_weaplimit_monitor = 1;
static uint32_t g_weaplimit_interval_ms = 2000u;
static int g_weaptables_relocate = 1;
static uint32_t g_weaptables_capacity = 4096u;
static int g_weaptables_active = 0;
static uint32_t g_weaptables_active_cap = 256u;

static void read_ini(void)
{
    char path[MAX_PATH];
    char dir[MAX_PATH];
    char* slash;
    int i;

    path[0] = 0;
    if (GetModuleFileNameA(g_self, dir, sizeof(dir))) {
        slash = strrchr(dir, '\\');
        if (slash) {
            *(slash + 1) = 0;
            _snprintf(path, sizeof(path), "%spoolexpand.ini", dir);
            path[sizeof(path) - 1] = 0;
        }
    }
    if (path[0] == 0) return;

    for (i = 0; i < NPOOLS; i++) {
        int m = (int)GetPrivateProfileIntA(g_pools[i].name, "multiplier", g_pools[i].mult, path);
        uint32_t a = (uint32_t)GetPrivateProfileIntA(g_pools[i].name, "size", 0, path);
        if (m < 1) m = 1;
        if (m > 8) m = 8;
        g_pools[i].mult = m;
        g_pools[i].abs_size = a;
    }
    g_entry_mult = (int)GetPrivateProfileIntA("entrypool", "multiplier", 1, path);
    if (g_entry_mult < 1) g_entry_mult = 1;
    if (g_entry_mult > 8) g_entry_mult = 8;
    g_entry_abs = (uint32_t)GetPrivateProfileIntA("entrypool", "size", 65536, path);
    g_dry_run = (int)GetPrivateProfileIntA("general", "dry_run", 0, path);
    g_force = (int)GetPrivateProfileIntA("general", "force", 0, path);
    g_weaplimit_monitor = (int)GetPrivateProfileIntA("weaplimit", "monitor", 1, path);
    {
        int iv = (int)GetPrivateProfileIntA("weaplimit", "interval_ms", 2000, path);
        if (iv < 250) iv = 250;
        if (iv > 60000) iv = 60000;
        g_weaplimit_interval_ms = (uint32_t)iv;
    }
    g_weaptables_relocate = (int)GetPrivateProfileIntA("weaptables", "relocate", 1, path);
    {
        int cap = (int)GetPrivateProfileIntA("weaptables", "capacity", 4096, path);
        if (cap < 512) cap = 512;
        if (cap > 16384) cap = 16384;
        g_weaptables_capacity = (uint32_t)cap;
    }
}

// --------------------------------------------------------------- memory I/O
static uint32_t rd32(uint32_t va) { return *(const uint32_t*)(uintptr_t)va; }

static bool bytes_eq(uint32_t va, const uint8_t* pat, int n)
{
    return memcmp((const void*)(uintptr_t)va, pat, (size_t)n) == 0;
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

// ------------------------------------------------------------ pool analysis
enum PoolState {
    POOL_FRESH = 0,     // head == 0 and memory still zero: DB_Init not run yet
    POOL_EMPTY,         // free list yields exactly *size* entries
    POOL_USED,          // some entries are allocated
    POOL_EXHAUSTED,     // head == 0 but memory is not zero
    POOL_BAD            // free list points outside the pool
};

static PoolState pool_state(uint32_t base, uint32_t size, uint32_t off, uint32_t stride)
{
    uint32_t head = rd32(base);
    uint32_t min = base + off;
    uint32_t max = min + size * stride;

    if (head == 0) {
        const uint8_t* p = (const uint8_t*)(uintptr_t)base;
        int i;
        for (i = 0; i < 256; i++) {
            if (p[i] != 0) return POOL_EXHAUSTED;
        }
        return POOL_FRESH;
    }

    {
        uint32_t n = 0;
        uint32_t p = head;
        while (p) {
            if (p < min || p >= max) return POOL_BAD;
            if (((p - min) % stride) != 0) return POOL_BAD;
            n++;
            if (n > size) return POOL_BAD;
            p = rd32(p);
        }
        return (n == size) ? POOL_EMPTY : POOL_USED;
    }
}

static const char* state_name(PoolState s)
{
    switch (s) {
    case POOL_FRESH: return "fresh (not initialized yet)";
    case POOL_EMPTY: return "empty (free list complete)";
    case POOL_USED: return "in use (entries allocated)";
    case POOL_EXHAUSTED: return "exhausted or broken (head == 0)";
    default: return "broken (free list out of range)";
    }
}

// ------------------------------------------------------------- patch bodies
// NOTE: the game init functions end with a plain ret (cdecl). Declaring them
// __stdcall left 8 bytes on the stack per call and shifted every esp-relative
// local afterwards (fixed 2026-11-24).
typedef void (__cdecl *init_fn_t)(void* pool, uint32_t size);

static void build_getter(uint8_t* out, uint32_t add_imm)
{
    // mov eax, [esp+4] ; imul eax, eax, 0x50 ; add eax, imm32 ; ret
    out[0] = 0x8B; out[1] = 0x44; out[2] = 0x24; out[3] = 0x04;
    out[4] = 0x69; out[5] = 0xC0;
    out[6] = (uint8_t)(IMG_STRIDE & 0xFF);
    out[7] = (uint8_t)((IMG_STRIDE >> 8) & 0xFF);
    out[8] = (uint8_t)((IMG_STRIDE >> 16) & 0xFF);
    out[9] = (uint8_t)((IMG_STRIDE >> 24) & 0xFF);
    out[10] = 0x05;
    out[11] = (uint8_t)(add_imm & 0xFF);
    out[12] = (uint8_t)((add_imm >> 8) & 0xFF);
    out[13] = (uint8_t)((add_imm >> 16) & 0xFF);
    out[14] = (uint8_t)((add_imm >> 24) & 0xFF);
    out[15] = 0xC3;
}

static const uint8_t ORIG_GETTER_A[16] = {
    0x8B, 0x44, 0x24, 0x04, 0x8D, 0x04, 0x80, 0xC1,
    0xE0, 0x04, 0x05, 0xE4, 0xE9, 0x50, 0x01, 0xC3
};
static const uint8_t ORIG_GETTER_B[16] = {
    0x8B, 0x44, 0x24, 0x04, 0x8D, 0x04, 0x80, 0xC1,
    0xE0, 0x04, 0x05, 0x08, 0xEA, 0x50, 0x01, 0xC3
};
static const uint8_t ORIG_IMGSIZE[6] = { 0xB8, 0x00, 0x15, 0x00, 0x00, 0xC3 };
static const uint8_t NEW_IMGSIZE[6]  = { 0xA1, 0xF0, 0xAF, 0xD4, 0x00, 0xC3 };

// ------------------------------------------------- material index table ----
// 0x35A9380 is a static array of Material* indexed by material index, with
// capacity 4992 (the stock material pool size).  0x35AE184 right behind it is
// the element count.  Raising the material pool without raising this array
// makes registration write past the end and corrupts the globals behind it
// (that is the 0x0073FA03 crash: a small integer where a Material* belongs).
#define MAT_TABLE_OLD  0x35A9380u
#define MAT_CAP_OLD    4992u
#define MAT_CAP_PUSH   0x712871u   // push 0x1380  (capacity argument)

static const uint32_t MAT_TABLE_REFS[] = {
    0x712876, 0x712883, 0x72E6C1, 0x7349B6, 0x734B53, 0x7375C9,
    0x7434A1, 0x74B465, 0x77EC6F, 0x77ED22, 0x77EF83
};
#define N_MAT_REFS (int)(sizeof(MAT_TABLE_REFS) / sizeof(MAT_TABLE_REFS[0]))

static int relocate_material_table(uint32_t new_size)
{
    uint32_t buf = 0;
    int i;

    for (i = 0; i < N_MAT_REFS; i++) {
        if (rd32(MAT_TABLE_REFS[i]) != MAT_TABLE_OLD) {
            log_line("ABORT: material table reference 0x%08X does not point at 0x%08X",
                     MAT_TABLE_REFS[i], MAT_TABLE_OLD);
            return 0;
        }
    }
    if (rd32(MAT_CAP_PUSH) != MAT_CAP_OLD) {
        log_line("ABORT: material table capacity push is %u, expected %u",
                 rd32(MAT_CAP_PUSH), MAT_CAP_OLD);
        return 0;
    }

    buf = (uint32_t)(uintptr_t)VirtualAlloc(NULL, new_size * 4,
                                            MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!buf) {
        log_line("ABORT: VirtualAlloc for the material table failed (%lu)", GetLastError());
        return 0;
    }
    for (i = 0; i < N_MAT_REFS; i++) {
        if (!write_mem(MAT_TABLE_REFS[i], (const uint8_t*)&buf, 4)) {
            log_line("ABORT: material table pointer patch failed at 0x%08X", MAT_TABLE_REFS[i]);
            return 0;
        }
    }
    if (!write_mem(MAT_CAP_PUSH, (const uint8_t*)&new_size, 4)) {
        log_line("ABORT: material table capacity patch failed");
        return 0;
    }
    log_line("material table relocated: 0x%08X -> 0x%08X, %d refs, capacity %u",
             MAT_TABLE_OLD, buf, N_MAT_REFS, new_size);
    return 1;
}

// ------------------------------------------------- global XAssetEntry pool ---
// 0x014342E0 is the global XAssetEntry[38400] array (16 bytes per entry).
// Slot 0 is reserved as the null sentinel; usable entries are 1..(size - 1).
// nextHash (+0xA), nextOverride (+0xC), and db_hashTable (0x131D740, 38400
// buckets) all store uint16_t indices with 0 as null, so the hard upper bound
// on total array slots is 65536 (max u16 index 65535 = 0xFFFF).
#define ENTRY_BASE_OLD       0x014342E0u
#define ENTRY_STRIDE         16u
#define ENTRY_ORIG_SIZE      38400u
#define ENTRY_MAX_SIZE       65536u
#define ENTRY_FREE_HEAD_VA   0x012EAB34u
#define ENTRY_COUNT_VA       0x01805CB0u
#define ENTRY_PEAK_VA        0x01805CB4u

enum EntryPatchKind {
    EP_BASE = 0,
    EP_NEXT_OVR,
    EP_FIRST,
    EP_LOOP_END,
    EP_LAST
};

struct EntryPatchSite {
    uint32_t va;
    uint32_t orig;
    EntryPatchKind kind;
};

static const EntryPatchSite ENTRY_PATCH_SITES[] = {
    { 0x00479C85u, 0x014342E0u, EP_BASE },
    { 0x00479CC8u, 0x014342E0u, EP_BASE },
    { 0x004DCEC4u, 0x014342E0u, EP_BASE },
    { 0x004DCF05u, 0x014342E0u, EP_BASE },
    { 0x004F3FB4u, 0x014342E0u, EP_BASE },
    { 0x005BC584u, 0x014342E0u, EP_BASE },
    { 0x005BC5A6u, 0x014342ECu, EP_NEXT_OVR },
    { 0x005CE194u, 0x014342E0u, EP_BASE },
    { 0x005EB5B4u, 0x014342E0u, EP_BASE },
    { 0x005EB5E5u, 0x014342E0u, EP_BASE },
    { 0x0068BAB4u, 0x014342E0u, EP_BASE },
    { 0x007FD470u, 0x014342F0u, EP_FIRST },
    { 0x007FD482u, 0x014342F0u, EP_FIRST },
    { 0x007FD488u, 0x014342E0u, EP_BASE },
    { 0x007FD490u, 0x00095FF0u, EP_LOOP_END },
    { 0x007FD498u, 0x014CA2D0u, EP_LAST },
    { 0x007FD5E4u, 0x014342E0u, EP_BASE },
    { 0x007FD6D1u, 0x014342E0u, EP_BASE },
    { 0x007FD734u, 0x014342E0u, EP_BASE },
    { 0x007FD794u, 0x014342E0u, EP_BASE },
    { 0x007FD7BAu, 0x014342E0u, EP_BASE },
    { 0x007FD92Cu, 0x014342E0u, EP_BASE },
    { 0x007FD9E3u, 0x014342E0u, EP_BASE },
    { 0x007FDB18u, 0x014342E0u, EP_BASE },
    { 0x007FDB4Eu, 0x014342E0u, EP_BASE },
    { 0x007FDC17u, 0x014342E0u, EP_BASE },
    { 0x007FDD85u, 0x014342E0u, EP_BASE },
    { 0x007FE529u, 0x014342E0u, EP_BASE },
    { 0x007FE674u, 0x014342E0u, EP_BASE },
    { 0x007FE6F9u, 0x014342E0u, EP_BASE },
    { 0x007FE7BBu, 0x014342E0u, EP_BASE },
    { 0x007FE964u, 0x014342E0u, EP_BASE },
    { 0x007FE9C8u, 0x014342E0u, EP_BASE },
};
#define N_ENTRY_REFS (int)(sizeof(ENTRY_PATCH_SITES) / sizeof(ENTRY_PATCH_SITES[0]))

static PoolState entrypool_state(void)
{
    uint32_t head = rd32(ENTRY_FREE_HEAD_VA);
    uint32_t cnt = rd32(ENTRY_COUNT_VA);
    uint32_t min = ENTRY_BASE_OLD + ENTRY_STRIDE;
    uint32_t max = ENTRY_BASE_OLD + ENTRY_ORIG_SIZE * ENTRY_STRIDE;

    if (head == 0) {
        const uint8_t* p = (const uint8_t*)(uintptr_t)ENTRY_BASE_OLD;
        int i;
        if (cnt != 0) return POOL_USED;
        for (i = 0; i < 256; i++) {
            if (p[i] != 0) return POOL_EXHAUSTED;
        }
        return POOL_FRESH;
    }

    if (cnt != 0) return POOL_USED;

    {
        uint32_t n = 0;
        uint32_t p = head;
        while (p) {
            if (p < min || p >= max) return POOL_BAD;
            if (((p - ENTRY_BASE_OLD) % ENTRY_STRIDE) != 0) return POOL_BAD;
            n++;
            if (n > ENTRY_ORIG_SIZE - 1u) return POOL_BAD;
            p = rd32(p);
        }
        return (n == ENTRY_ORIG_SIZE - 1u) ? POOL_EMPTY : POOL_USED;
    }
}

static uint32_t entry_site_new_val(EntryPatchKind kind, uint32_t new_base, uint32_t new_size)
{
    switch (kind) {
    case EP_BASE:     return new_base;
    case EP_NEXT_OVR: return new_base + 0x0Cu;
    case EP_FIRST:    return new_base + ENTRY_STRIDE;
    case EP_LOOP_END: return (new_size - 1u) * ENTRY_STRIDE;
    case EP_LAST:     return new_base + (new_size - 1u) * ENTRY_STRIDE;
    default:          return 0;
    }
}

static int verify_entrypool(uint32_t new_size, PoolState* out_state)
{
    int i;
    PoolState st;

    if (new_size < ENTRY_ORIG_SIZE || new_size > ENTRY_MAX_SIZE) {
        log_line("ABORT: entrypool size %u out of valid range [%u..%u]",
                 new_size, ENTRY_ORIG_SIZE, ENTRY_MAX_SIZE);
        return 0;
    }
    for (i = 0; i < N_ENTRY_REFS; i++) {
        uint32_t cur = rd32(ENTRY_PATCH_SITES[i].va);
        if (cur != ENTRY_PATCH_SITES[i].orig) {
            log_line("ABORT: entrypool ref[%d] at 0x%08X is 0x%08X, expected 0x%08X",
                     i + 1, ENTRY_PATCH_SITES[i].va, cur, ENTRY_PATCH_SITES[i].orig);
            return 0;
        }
    }
    st = entrypool_state();
    log_line("entrypool 0x%08X state: %s (count=%u)",
             ENTRY_BASE_OLD, state_name(st), rd32(ENTRY_COUNT_VA));
    if (!g_force && st != POOL_FRESH && st != POOL_EMPTY) {
        log_line("ABORT: entrypool already holds assets; replacing it would orphan them.");
        log_line("       (set force=1 in poolexpand.ini to override, at your own risk)");
        return 0;
    }
    *out_state = st;
    return 1;
}

static int apply_entrypool(uint32_t new_size, PoolState st)
{
    uint32_t new_base;
    int i;

    new_base = (uint32_t)(uintptr_t)VirtualAlloc(NULL, new_size * ENTRY_STRIDE,
                                                 MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (!new_base) {
        log_line("ABORT: VirtualAlloc for entrypool failed (%lu)", GetLastError());
        return 0;
    }
    log_line("entrypool: new buffer 0x%08X, %u slots (%u usable), %u bytes",
             new_base, new_size, new_size - 1u, new_size * ENTRY_STRIDE);

    // If DB_InitPools has not run yet (POOL_FRESH), leave the new buffer zeroed
    // and let the patched DB_InitPools loop build the free list itself.
    // Otherwise rebuild the free list in the new buffer and update the head.
    if (st != POOL_FRESH) {
        uint32_t idx;
        for (idx = 1u; idx + 1u < new_size; idx++) {
            uint32_t ent = new_base + idx * ENTRY_STRIDE;
            *(uint32_t*)(uintptr_t)ent = ent + ENTRY_STRIDE;
        }
        *(uint32_t*)(uintptr_t)(new_base + (new_size - 1u) * ENTRY_STRIDE) = 0;
        *(uint32_t*)(uintptr_t)ENTRY_FREE_HEAD_VA = new_base + ENTRY_STRIDE;
        log_line("entrypool: rebuilt free list in new buffer (head=0x%08X)",
                 new_base + ENTRY_STRIDE);
    }

    for (i = 0; i < N_ENTRY_REFS; i++) {
        uint32_t val = entry_site_new_val(ENTRY_PATCH_SITES[i].kind, new_base, new_size);
        if (!write_mem(ENTRY_PATCH_SITES[i].va, (const uint8_t*)&val, 4)) {
            log_line("ABORT: entrypool patch failed at ref[%d] 0x%08X",
                     i + 1, ENTRY_PATCH_SITES[i].va);
            return 0;
        }
    }

    for (i = 0; i < N_ENTRY_REFS; i++) {
        uint32_t va = ENTRY_PATCH_SITES[i].va;
        const uint8_t* b = (const uint8_t*)(uintptr_t)va;
        log_line("readback entrypool[%2d] 0x%08X: %02X %02X %02X %02X (0x%08X)",
                 i + 1, va, b[0], b[1], b[2], b[3], rd32(va));
    }
    log_line("readback entrypool freehead 0x%08X: 0x%08X",
             ENTRY_FREE_HEAD_VA, rd32(ENTRY_FREE_HEAD_VA));
    log_line("entrypool: %u -> %u", ENTRY_ORIG_SIZE, new_size);
    return 1;
}

// ------------------------------------------------------------------- worker
static PoolCfg* find_pool(int type)
{
    int i;
    for (i = 0; i < NPOOLS; i++) {
        if (g_pools[i].type == type) return &g_pools[i];
    }
    return NULL;
}

static void apply_patches(void)
{
    int i;
    int any = 0;
    int entry_want = 0;
    uint32_t entry_new_size = ENTRY_ORIG_SIZE;
    PoolState st;
    PoolState entry_st = POOL_FRESH;
    PoolCfg* img;
    PoolCfg* mat;

    read_ini();

    log_line("---- poolexpand start ----");

    // ---- the size table must look like the exe we were built for ----------
    for (i = 0; i < NPOOLS; i++) {
        uint32_t cur = rd32(T_SIZE + 4 * g_pools[i].type);
        if (cur != g_pools[i].orig) {
            log_line("ABORT: %s capacity is %u, expected %u (wrong exe version?)",
                     g_pools[i].name, cur, g_pools[i].orig);
            return;
        }
    }
    log_line("size table matches this exe (image 5376, material 4992, xanim 5200, xmodel 1400, techset 2048)");

    // ---- compute target sizes -------------------------------------------
    for (i = 0; i < NPOOLS; i++) {
        PoolCfg* p = &g_pools[i];
        p->new_size = p->abs_size ? p->abs_size : p->orig * (uint32_t)p->mult;
        log_line("config: %-8s x%d -> %u (abs %u)", p->name, p->mult, p->new_size, p->abs_size);
        if (p->new_size != p->orig) any = 1;
    }
    entry_new_size = g_entry_abs ? g_entry_abs : ENTRY_ORIG_SIZE * (uint32_t)g_entry_mult;
    if (entry_new_size > ENTRY_MAX_SIZE) {
        log_line("WARNING: entrypool target %u exceeds u16 index limit (%u); clamping to %u",
                 entry_new_size, ENTRY_MAX_SIZE, ENTRY_MAX_SIZE);
        entry_new_size = ENTRY_MAX_SIZE;
    }
    log_line("config: %-8s x%d -> %u (abs %u)", "entrypool", g_entry_mult, entry_new_size, g_entry_abs);
    if (entry_new_size != ENTRY_ORIG_SIZE) entry_want = 1;

    if (!any && !entry_want) {
        log_line("nothing to do: every multiplier is 1");
        return;
    }

    img = find_pool(8);
    mat = find_pool(6);

    // ---- verify every code byte we are going to touch --------------------
    for (i = 0; i < NPOOLS; i++) {
        PoolCfg* p = &g_pools[i];
        if (p->new_size == p->orig) continue;
        if (p->type == 8) {
            if (!bytes_eq(GETTER_A_VA, ORIG_GETTER_A, 16)) {
                log_line("ABORT: getter 0x%08X does not match expected bytes", GETTER_A_VA);
                return;
            }
            if (!bytes_eq(GETTER_B_VA, ORIG_GETTER_B, 16)) {
                log_line("ABORT: getter 0x%08X does not match expected bytes", GETTER_B_VA);
                return;
            }
            if (!bytes_eq(IMGSIZE_GET_VA, ORIG_IMGSIZE, 6)) {
                log_line("ABORT: image size getter 0x%08X does not match", IMGSIZE_GET_VA);
                return;
            }
        } else if (p->type == 6) {
            if (rd32(MAT_GUARD_VA + 1) != p->orig ||
                *(const uint8_t*)(uintptr_t)MAT_GUARD_VA != 0x3D) {
                log_line("ABORT: material guard at 0x%08X does not hold %u", MAT_GUARD_VA, p->orig);
                return;
            }
        }
    }
    if (any) log_line("byte verification: ok");

    // ---- pool state ------------------------------------------------------
    for (i = 0; i < NPOOLS; i++) {
        PoolCfg* p = &g_pools[i];
        if (p->new_size == p->orig) continue;
        st = pool_state(rd32(T_PTR + 4 * p->type), p->orig, p->off, p->stride);
        log_line("%s pool 0x%08X state: %s", p->name, rd32(T_PTR + 4 * p->type), state_name(st));
        if (!g_force && st != POOL_FRESH && st != POOL_EMPTY) {
            log_line("ABORT: the %s pool already holds assets; replacing it would orphan them.", p->name);
            log_line("       (set force=1 in poolexpand.ini to override, at your own risk)");
            return;
        }
    }
    if (entry_want) {
        if (!verify_entrypool(entry_new_size, &entry_st)) {
            // skip only the entry pool; image/material patches still apply
            log_line("entrypool: SKIPPED (verification failed), stays at %u", ENTRY_ORIG_SIZE);
            entry_want = 0;
        } else {
            log_line("entrypool verification: ok (%d refs)", N_ENTRY_REFS);
        }
    }

    if (g_dry_run) {
        log_line("dry_run=1: verification finished, nothing was written.");
        return;
    }

    // ---- allocate the new pools -----------------------------------------
    for (i = 0; i < NPOOLS; i++) {
        PoolCfg* p = &g_pools[i];
        if (p->new_size == p->orig) continue;
        p->new_pool = (uint32_t)(uintptr_t)VirtualAlloc(NULL, p->new_size * p->stride,
                                                        MEM_COMMIT | MEM_RESERVE,
                                                        PAGE_READWRITE);
        if (!p->new_pool) {
            log_line("ABORT: VirtualAlloc for the %s pool failed (%lu)", p->name, GetLastError());
            return;
        }
        log_line("%s pool: new buffer 0x%08X, %u bytes, initFn 0x%08X",
                 p->name, p->new_pool, p->new_size * p->stride,
                 rd32(T_INIT + 4 * p->type));
        ((init_fn_t)(uintptr_t)rd32(T_INIT + 4 * p->type))((void*)(uintptr_t)p->new_pool, p->new_size);
    }

    // ---- write the tables ------------------------------------------------
    for (i = 0; i < NPOOLS; i++) {
        PoolCfg* p = &g_pools[i];
        uint8_t buf[4];
        if (p->new_size == p->orig) continue;
        *(uint32_t*)buf = p->new_size;
        if (!write_mem(T_SIZE + 4 * p->type, buf, 4)) {
            log_line("ABORT: size table write failed for %s", p->name);
            return;
        }
        *(uint32_t*)buf = p->new_pool;
        if (!write_mem(T_PTR + 4 * p->type, buf, 4)) {
            log_line("ABORT: ptr table write failed for %s", p->name);
            return;
        }
        log_line("%s: size table and ptr table updated", p->name);
    }

    // ---- write the code patches -----------------------------------------
    // NOTE: driven by the same loop that already updated the tables, because
    // find_pool() based pointers turned out to be unreliable at runtime.
    if (any) log_line("find_pool check: img=%p mat=%p", (void*)img, (void*)mat);
    for (i = 0; i < NPOOLS; i++) {
        PoolCfg* p = &g_pools[i];
        uint8_t g[16];
        if (p->new_size == p->orig) continue;

        if (p->type == 8) {
            uint32_t add_a = p->new_pool + IMG_ENTRY_OFF;
            uint32_t add_b = p->new_pool + 0x28;
            build_getter(g, add_a);
            log_line("patching getter A 0x%08X -> add eax,0x%08X", GETTER_A_VA, add_a);
            if (!write_mem(GETTER_A_VA, g, 16)) { log_line("ABORT: getter A write failed"); return; }
            build_getter(g, add_b);
            log_line("patching getter B 0x%08X -> add eax,0x%08X", GETTER_B_VA, add_b);
            if (!write_mem(GETTER_B_VA, g, 16)) { log_line("ABORT: getter B write failed"); return; }
            log_line("patching size getter 0x%08X -> mov eax,[0xD4AFF0]", IMGSIZE_GET_VA);
            if (!write_mem(IMGSIZE_GET_VA, NEW_IMGSIZE, 6)) { log_line("ABORT: size getter write failed"); return; }
        } else if (p->type == 6) {
            uint8_t buf[4];
            *(uint32_t*)buf = p->new_size;
            log_line("patching material guard 0x%08X -> cmp eax,%u", MAT_GUARD_VA, p->new_size);
            if (!write_mem(MAT_GUARD_VA + 1, buf, 4)) { log_line("ABORT: material guard write failed"); return; }
            // the material index table has to grow with the pool
            if (!relocate_material_table(p->new_size)) { log_line("ABORT: material table relocation failed"); return; }
        }
    }

    // ---- read everything back: this is the ground truth ------------------
    if (any) {
        char hex[3 * 16 + 1];
        int k;
        const uint8_t* bb;
        bb = (const uint8_t*)(uintptr_t)GETTER_A_VA;
        for (k = 0; k < 16; k++) _snprintf(hex + 3 * k, 4, "%02X ", bb[k]);
        log_line("readback getter A : %s", hex);
        bb = (const uint8_t*)(uintptr_t)GETTER_B_VA;
        for (k = 0; k < 16; k++) _snprintf(hex + 3 * k, 4, "%02X ", bb[k]);
        log_line("readback getter B : %s", hex);
        log_line("readback size get : %02X %02X %02X %02X %02X %02X",
                 ((const uint8_t*)(uintptr_t)IMGSIZE_GET_VA)[0],
                 ((const uint8_t*)(uintptr_t)IMGSIZE_GET_VA)[1],
                 ((const uint8_t*)(uintptr_t)IMGSIZE_GET_VA)[2],
                 ((const uint8_t*)(uintptr_t)IMGSIZE_GET_VA)[3],
                 ((const uint8_t*)(uintptr_t)IMGSIZE_GET_VA)[4],
                 ((const uint8_t*)(uintptr_t)IMGSIZE_GET_VA)[5]);
        log_line("readback matguard: %02X %02X %02X %02X %02X  (imm %u)",
                 ((const uint8_t*)(uintptr_t)MAT_GUARD_VA)[0],
                 ((const uint8_t*)(uintptr_t)MAT_GUARD_VA)[1],
                 ((const uint8_t*)(uintptr_t)MAT_GUARD_VA)[2],
                 ((const uint8_t*)(uintptr_t)MAT_GUARD_VA)[3],
                 ((const uint8_t*)(uintptr_t)MAT_GUARD_VA)[4],
                 rd32(MAT_GUARD_VA + 1));
        log_line("readback tables  : image size %u ptr 0x%08X | material size %u ptr 0x%08X",
                 rd32(T_SIZE + 4 * 8), rd32(T_PTR + 4 * 8),
                 rd32(T_SIZE + 4 * 6), rd32(T_PTR + 4 * 6));
        log_line("readback frelist: image head 0x%08X, material head 0x%08X",
                 rd32(rd32(T_PTR + 4 * 8)), rd32(rd32(T_PTR + 4 * 6)));
    }

    if (entry_want) {
        if (!apply_entrypool(entry_new_size, entry_st)) {
            return;
        }
    }

    log_line("RESULT: ok");
    for (i = 0; i < NPOOLS; i++) {
        PoolCfg* p = &g_pools[i];
        log_line("  %-8s %u -> %u (pool 0x%08X)", p->name, p->orig, p->new_size,
                 p->new_size == p->orig ? rd32(T_PTR + 4 * p->type) : p->new_pool);
    }
}

// ------------------------------------------------------------ crash report
// Count how many entries of a pool are still free, without trusting the list.
static int pool_free_count(uint32_t base, uint32_t size, uint32_t stride, uint32_t off)
{
    uint32_t min = base + off;
    uint32_t max = min + size * stride;
    uint32_t n = 0;
    uint32_t p;

    __try {
        p = rd32(base);
        while (p) {
            if (p < min || p >= max) break;
            if (((p - min) % stride) != 0) break;
            n++;
            if (n > size) break;
            p = rd32(p);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return -1;
    }
    return (int)n;
}

// entry geometry of the pools, derived offline from each initFn (s1_geom.py)
static const struct { int type; uint32_t off; uint32_t stride; } g_geom[] = {
    { 0, 4, 0xC },  { 3, 4, 0x18 }, { 4, 4, 0x68 }, { 5, 4, 0xF8 },
    { 6, 8, 0x70 }, { 7, 4, 0x98 }, { 8, 4, 0x50 }, { 10, 4, 0xC },
    { 16, 4, 0x24 }, { 18, 4, 0x24 }, { 20, 4, 0x24 }, { 21, 4, 0x14 },
    { 22, 4, 0xC }, { 24, 4, 0x8 }, { 31, 4, 0x1C }, { 32, 4, 0x44 },
    { 34, 4, 0x8 }, { 41, 4, 0xC }, { 42, 4, 0x14 }, { 43, 4, 0x24 },
    { 45, 4, 0x1C }, { 46, 4, 0x38 }, { 47, 4, 0x3C }, { 48, 4, 0xC },
    { 49, 4, 0xC }, { 51, 4, 0x14 }, { 54, 4, 0x8 }, { 55, 4, 0xC },
    { 56, 4, 0xC }, { 57, 4, 0x10 },
};

static bool pool_geom(int type, uint32_t* off, uint32_t* stride)
{
    int i;
    for (i = 0; i < (int)(sizeof(g_geom) / sizeof(g_geom[0])); i++) {
        if (g_geom[i].type == type) {
            *off = g_geom[i].off;
            *stride = g_geom[i].stride;
            return true;
        }
    }
    return false;
}

static void safe_str(uint32_t p, char* out, int n)
{
    int i;
    out[0] = 0;
    if (!p) return;
    __try {
        for (i = 0; i < n - 1; i++) {
            char ch = *(const char*)(uintptr_t)(p + i);
            out[i] = ch;
            if (!ch) break;
        }
        out[i] = 0;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        out[0] = 0;
    }
}

// If the bogus pointer looks like an index, show which asset it would name.
static void explain_index(uint32_t v, const char* who)
{
    static const struct { int type; uint32_t off; uint32_t stride; const char* name; } tab[] = {
        { 8, 4, 0x50, "image" },
        { 6, 8, 0x70, "material" },
        { 5, 4, 0xF8, "xmodel" },
        { 4, 4, 0x68, "xanim" },
        { 7, 4, 0x98, "techset" },
    };
    int i;
    char nm[64];

    if (v >= 0x10000u) return;
    for (i = 0; i < (int)(sizeof(tab) / sizeof(tab[0])); i++) {
        uint32_t base = rd32(T_PTR + 4 * tab[i].type);
        uint32_t size = rd32(T_SIZE + 4 * tab[i].type);
        uint32_t ent;
        uint32_t nameptr;
        if (!base || v >= size) continue;
        ent = base + tab[i].off + v * tab[i].stride;
        __try {
            nameptr = rd32(ent);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            continue;
        }
        safe_str(nameptr, nm, (int)sizeof(nm));
        log_line("!! %s = 0x%X looks like an index: %s[%u] at 0x%08X, name ptr 0x%08X \"%s\"",
                 who, v, tab[i].name, v, ent, nameptr, nm);
    }
}

static LONG WINAPI pool_crash_filter(EXCEPTION_POINTERS* ep)
{
    DWORD code = ep->ExceptionRecord->ExceptionCode;
    CONTEXT* c = ep->ContextRecord;
    int t;
    uint32_t a;
    int n;

    if (code != EXCEPTION_ACCESS_VIOLATION) return EXCEPTION_CONTINUE_SEARCH;

    log_line("!! exception 0x%08X at eip 0x%08X, target 0x%08X (%s)",
             code, c->Eip, (uint32_t)ep->ExceptionRecord->ExceptionInformation[1],
             ep->ExceptionRecord->ExceptionInformation[0] ? "write" : "read");
    log_line("!! eax %08X ebx %08X ecx %08X edx %08X",
             c->Eax, c->Ebx, c->Ecx, c->Edx);
    log_line("!! esi %08X edi %08X ebp %08X esp %08X",
             c->Esi, c->Edi, c->Ebp, c->Esp);

    explain_index(c->Edi, "edi");
    explain_index(c->Ebx, "ebx");
    explain_index(c->Esi, "esi");

    // 0x35A9380 is a static 0x1380-byte pointer buffer that 0x73FDE0 sorts with
    // the crashing comparator; 0x35AE184 holds the element count.
    {
        uint32_t cnt = rd32(0x35AE184);
        uint32_t n2 = 0, i2;
        log_line("!! sort buffer 0x35A9380: count = %u", cnt);
        for (i2 = 0; i2 < cnt && i2 < 1400; i2++) {
            uint32_t v;
            __try {
                v = rd32(0x35A9380 + i2 * 4);
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                break;
            }
            if (v < 0x10000u) {
                log_line("!!   buf[%u] = 0x%08X  (small value!)", i2, v);
                if (++n2 > 24) break;
            }
        }
        log_line("!! small entries found: %u", n2);
    }

    // crude stack backtrace: every dword that lands inside .text is a candidate
    n = 0;
    log_line("!! stack scan:");
    for (a = c->Esp; a < c->Esp + 0x800 && n < 48; a += 4) {
        uint32_t v;
        __try {
            v = *(const uint32_t*)(uintptr_t)a;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            break;
        }
        if (v > 0x401000u && v < 0xB54400u) {
            log_line("!!   [%08X] %08X", a, v);
            n++;
        }
    }

    for (t = 0; t < 60; t++) {
        uint32_t base = rd32(T_PTR + 4 * t);
        uint32_t size = rd32(T_SIZE + 4 * t);
        uint32_t off = 4, stride = 0;
        int freecnt;
        if (!base || !size) continue;
        if (!pool_geom(t, &off, &stride)) {
            log_line("!! type %2d pool 0x%08X size %u (stride unknown)", t, base, size);
            continue;
        }
        freecnt = pool_free_count(base, size, stride, off);
        log_line("!! type %2d pool 0x%08X size %u free %d used %d",
                 t, base, size, freecnt,
                 freecnt < 0 ? -1 : (int)size - freecnt);
    }
    return EXCEPTION_CONTINUE_SEARCH;
}

#ifdef POOLEXPAND_SHIM
// ------------------------------------------- weapon dedup tables relocation --
// Three static 256-slot pointer dedup tables in .data (all counters stay put):
//   0x0324A158[256] (sharedAmmoCap, counter 0x0324AD58)
//   0x0324A558[256] (ammo,          counter 0x0324A154)
//   0x0324A958[256] (clip,          counter 0x0324A150)
// Disp32 VA = file_offset + 0x00400C00 (.text VA=0x00401000, RawOff=0x000400).
#define WEAP_COUNT_VA    0x0324D990u
#define WEAP_CLIP_VA     0x0324A150u
#define WEAP_AMMO_VA     0x0324A154u
#define WEAP_SHCAP_VA    0x0324AD58u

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

struct WeapTableSpec {
    const char* name;
    uint32_t old_base;
    uint32_t cnt_va;
    const uint32_t* refs;
    int nrefs;
};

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

static void apply_weaptables(void)
{
    static const WeapTableSpec specs[3] = {
        { "sharedcap", WEAPTBL_SHCAP_OLD, WEAP_SHCAP_VA, SHCAP_TABLE_REFS, (int)(sizeof(SHCAP_TABLE_REFS) / sizeof(SHCAP_TABLE_REFS[0])) },
        { "ammo",      WEAPTBL_AMMO_OLD,  WEAP_AMMO_VA,  AMMO_TABLE_REFS,  (int)(sizeof(AMMO_TABLE_REFS) / sizeof(AMMO_TABLE_REFS[0])) },
        { "clip",      WEAPTBL_CLIP_OLD,  WEAP_CLIP_VA,  CLIP_TABLE_REFS,  (int)(sizeof(CLIP_TABLE_REFS) / sizeof(CLIP_TABLE_REFS[0])) },
    };
    uint32_t new_bufs[3] = { 0, 0, 0 };
    uint32_t cap;
    int t, i;

    read_ini();
    if (!g_weaptables_relocate) {
        log_line("weaptables: SKIPPED (relocate=0)");
        return;
    }
    cap = g_weaptables_capacity;
    log_line("weaptables: verifying 27 refs (capacity=%u)", cap);

    for (t = 0; t < 3; t++) {
        for (i = 0; i < specs[t].nrefs; i++) {
            uint32_t va = specs[t].refs[i];
            if (!weap_addr_readable(va) || !weap_addr_readable(va + 3u)) {
                log_line("weaptables: SKIPPED (%s ref 0x%08X not readable)", specs[t].name, va);
                return;
            }
            if (rd32(va) != specs[t].old_base) {
                log_line("weaptables: SKIPPED (%s ref 0x%08X is 0x%08X, expected 0x%08X)",
                         specs[t].name, va, rd32(va), specs[t].old_base);
                return;
            }
        }
        if (!weap_addr_readable(specs[t].cnt_va) || !weap_addr_readable(specs[t].cnt_va + 3u) ||
            !weap_addr_readable(specs[t].old_base) || !weap_addr_readable(specs[t].old_base + 3u)) {
            log_line("weaptables: SKIPPED (%s data address not readable)", specs[t].name);
            return;
        }
        if (rd32(specs[t].cnt_va) != 0) {
            log_line("weaptables: SKIPPED (%s counter 0x%08X is %u, already initialized)",
                     specs[t].name, specs[t].cnt_va, rd32(specs[t].cnt_va));
            return;
        }
        if (rd32(specs[t].old_base) != 0) {
            log_line("weaptables: SKIPPED (%s[0] at 0x%08X is 0x%08X, already initialized)",
                     specs[t].name, specs[t].old_base, rd32(specs[t].old_base));
            return;
        }
    }

    if (g_dry_run) {
        log_line("weaptables: SKIPPED (dry_run=1, verification ok)");
        return;
    }

    for (t = 0; t < 3; t++) {
        new_bufs[t] = (uint32_t)(uintptr_t)VirtualAlloc(NULL, cap * 4u,
                                                        MEM_COMMIT | MEM_RESERVE,
                                                        PAGE_READWRITE);
        if (!new_bufs[t]) {
            DWORD err = GetLastError();
            int k;
            for (k = 0; k < t; k++) {
                if (new_bufs[k]) VirtualFree((LPVOID)(uintptr_t)new_bufs[k], 0, MEM_RELEASE);
            }
            log_line("weaptables: SKIPPED (VirtualAlloc failed for %s, err=%lu)",
                     specs[t].name, err);
            return;
        }
    }

    for (t = 0; t < 3; t++) {
        for (i = 0; i < specs[t].nrefs; i++) {
            uint32_t va = specs[t].refs[i];
            if (!write_mem(va, (const uint8_t*)&new_bufs[t], 4)) {
                int rt, ri;
                log_line("weaptables: ABORT (write_mem failed at %s ref 0x%08X), rolling back",
                         specs[t].name, va);
                // put every ref already written back to its stock base so the
                // exe never runs with a half-relocated table
                for (rt = 0; rt <= t; rt++) {
                    int lim = (rt == t) ? i : specs[rt].nrefs;
                    for (ri = 0; ri < lim; ri++) {
                        if (!write_mem(specs[rt].refs[ri], (const uint8_t*)&specs[rt].old_base, 4))
                            log_line("weaptables: ROLLBACK FAILED at 0x%08X", specs[rt].refs[ri]);
                    }
                }
                return;
            }
        }
    }

    for (t = 0; t < 3; t++) {
        for (i = 0; i < specs[t].nrefs; i++) {
            uint32_t va = specs[t].refs[i];
            uint32_t rb = rd32(va);
            if (rb != new_bufs[t]) {
                log_line("weaptables: ABORT (readback mismatch at %s ref 0x%08X: 0x%08X != 0x%08X)",
                         specs[t].name, va, rb, new_bufs[t]);
                return;
            }
        }
        log_line("weaptables: %-9s 0x%08X -> 0x%08X, %d refs, capacity %u",
                 specs[t].name, specs[t].old_base, new_bufs[t], specs[t].nrefs, cap);
    }

    g_weaptables_active = 1;
    g_weaptables_active_cap = cap;
}

// ---------------------------------------------------- weapon limit monitor ---
// Strictly read-only background monitor for the 4 weapon counters in t6mp.exe.
// Does NOT write game memory, VirtualProtect, or hook.
//
// Display convention:
//   0x0324D990 (bg_lastParsedWeaponIndex): 0-based last registered weapon
//     index; BG_GetNumWeapons (0x004707B0) returns [0x0324D990] + 1 because
//     slot 0 is defaultweapon_mp.  We log [0x0324D990] + 1 to match
//     BG_GetNumWeapons (1..256 valid, >= 257 overflows the 256-slot tables).
//   0x0324A150 (clip dedup table 0x0324A958 count): initialized to 1 for "none".
//   0x0324A154 (ammo dedup table 0x0324A558 count): initialized to 1 for "none".
//   0x0324AD58 (sharedAmmoCap table 0x0324A158 count): initialized to 1 for "none".
//     Lives right after stock 0x0324A958[256], so unpatched clip overflow
//     overwrites it with a WeaponVariantDef* pointer (> 0x10000).

static DWORD WINAPI weaplimit_monitor_thread(LPVOID param)
{
    int has_prev = 0;
    uint32_t prev_weap = 0, prev_clip = 0, prev_ammo = 0, prev_shcap = 0;
    uint32_t peak_weap = 0, peak_clip = 0, peak_ammo = 0, peak_shcap = 0;
    uint32_t tbl_cap  = g_weaptables_active ? g_weaptables_active_cap : 256u;
    uint32_t tbl_warn = g_weaptables_active ? ((tbl_cap * 9u) / 10u) : 240u;
    (void)param;

    for (;;) {
        uint32_t raw_weap = 0, clip = 0, ammo = 0, shcap = 0;
        int ok = 0;

        if (weap_addr_readable(WEAP_COUNT_VA) &&
            weap_addr_readable(WEAP_CLIP_VA) &&
            weap_addr_readable(WEAP_AMMO_VA) &&
            weap_addr_readable(WEAP_SHCAP_VA)) {
            __try {
                raw_weap = *(const volatile uint32_t*)(uintptr_t)WEAP_COUNT_VA;
                clip     = *(const volatile uint32_t*)(uintptr_t)WEAP_CLIP_VA;
                ammo     = *(const volatile uint32_t*)(uintptr_t)WEAP_AMMO_VA;
                shcap    = *(const volatile uint32_t*)(uintptr_t)WEAP_SHCAP_VA;
                ok = 1;
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                ok = 0;
            }
        }

        if (ok) {
            uint32_t weap = (raw_weap == 0xFFFFFFFFu) ? 0xFFFFFFFFu : (raw_weap + 1u);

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

        Sleep(g_weaplimit_interval_ms);
    }
    return 0;
}
#endif

// ------------------------------------------------------------ plugin object
class PoolExpandPlugin {
public:
    virtual ~PoolExpandPlugin() {}
    virtual int api_version() { return 1; }
    virtual const char* plugin_name() { return "PoolExpand: image/material asset pool expansion"; }
    virtual bool supports_game(int game) { (void)game; return true; }
    virtual void on_game_ready(void* sdk) { (void)sdk; }
    virtual void noop() {}
};

static PoolExpandPlugin* g_plugin = NULL;

// exported through poolexpand.def so the export table holds the plain cdecl name
extern "C" PoolExpandPlugin* __cdecl on_initialize(void)
{
    if (!g_plugin) {
        g_plugin = new PoolExpandPlugin();
        // patch as early as possible: on_initialize is called while the plugin
        // is being loaded, i.e. before the game starts touching the pools.
        apply_patches();
    }
    return g_plugin;
}

BOOL APIENTRY DllMain(HMODULE mod, DWORD reason, LPVOID reserved)
{
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        g_self = mod;
        DisableThreadLibraryCalls(mod);
        log_open();
        // write something immediately: this distinguishes "the DLL was never
        // loaded" from "loaded but on_initialize was never called".
        {
            char self[MAX_PATH];
            if (GetModuleFileNameA(mod, self, sizeof(self)))
                log_line("dll attached to pid %lu from %s", GetCurrentProcessId(), self);
            else
                log_line("dll attached to pid %lu (path unknown)", GetCurrentProcessId());
        }
#ifdef POOLEXPAND_SHIM
        // As a proxy DLL the loader calls us before WinMain, which is earlier
        // than DB_Init, so patching right here is the whole point.
        apply_patches();
        apply_weaptables();
        log_line("weaptables status: %s (capacity=%u)",
                 g_weaptables_active ? "active" : "inactive",
                 g_weaptables_active ? g_weaptables_active_cap : 256u);
        if (g_weaplimit_monitor) {
            HANDLE th = CreateThread(NULL, 0, weaplimit_monitor_thread, NULL, 0, NULL);
            if (th) {
                CloseHandle(th);
                log_line("weaplimit monitor started (interval %u ms)", g_weaplimit_interval_ms);
            } else {
                log_line("weaplimit monitor failed to start (%lu)", GetLastError());
            }
        } else {
            log_line("weaplimit monitor disabled");
        }
        AddVectoredExceptionHandler(1, pool_crash_filter);
        log_line("crash filter installed");
#endif
    }
    return TRUE;
}

