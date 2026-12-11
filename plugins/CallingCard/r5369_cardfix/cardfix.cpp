// CardFix - Plutonium r5369 (t6mp LAN) V1 SDK plugin.
// Fixes the calling card "Hexed" bug (see _modtools\CallingCard\README.md section 8).
//
// Root cause (measured with cardmon): the type-1 public profile cache has 18 slots
// keyed by (xuid, controller). In an 18-player match the snapshot parser keys every
// client with controller -1, while UI / own-profile refresh paths add controller 0
// keys -> 19+ keys for 18 slots -> LRU churn; a lookup on an evicted key allocates
// an empty slot and returns -1 -> emblem_bg_default (Hexed).
//
// Fix A (fix_keys): the 4 call sites that can allocate a type-1 entry
//   (sub_425E80 generic @0x425EC9, sub_4B69C0 @0x4B6A24, sub_5DEE50 @0x5DEEB8,
//    sub_696170 @0x6961D7) are redirected to alloc_wrapper(). For type 1 with
//   controller != -1, if a controller -1 entry for the same xuid exists it is
//   returned instead of allocating a second key. If that entry has stayed invalid
//   (flags & 2 == 0) longer than invalid_grace_ms, the original allocator is used
//   (menus / players not in the session keep their old DW path).
// Fix B (fix_c1): in sub_5BF5C0 the "emblem render enqueue failed" branch
//   (jz @0x5BF907) is NOPed, so the card row is marked valid even when the
//   4-slot emblem render queue is full. The emblem render is retried by the
//   existing "flags & 0x10 and no slug" path.
// Fix C (bot_cards): bot card row = clientNum % sub_5C08B0() at 0x5BF70C is
//   replaced by a per-match shuffle of a configurable row list (default: all 117
//   weapons-page rows + DLC flag rows 542-547 replaced by mp_cardtest).
// Fix D (fix_slug_leak): sub_5E05B0 (Live/session re-init, also runs when going
//   back to the menu after a match) memsets every profile cache pool without
//   calling the slot destructor sub_91A950, so the 18 emblem_slug render targets
//   held by type-1/2 entries are never released and pending renders are never
//   cancelled -> from then on no emblem ever renders. The memset call @0x5E05ED
//   is redirected to clear_pool(), which runs the pool's destructor on every slot
//   (as normal LRU eviction in sub_6EB060 does) and then clears the pool.
//
// Every patch site is verified byte-for-byte before writing; any mismatch ->
// nothing is written. Partial failure -> all written sites are restored.
// Addresses are for games\t6mp.exe (md5 e1950677...). Comments are ASCII.

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <stdlib.h>

#define PLUTONIUM_SDK_VERSION 1u
#include "untrusted/plutonium_sdk.hpp"

// ------------------------------------------------------------------ addresses
#define ALLOC_VA        0x006EB060u   // sub_6EB060(ctrl, xuid_lo, xuid_hi, type)
#define TYPE_TABLE_VA   0x01020AE0u
#define T1_POOL_VA      0x02F382B0u
#define T1_COUNT        18
#define SLOT_SIZE       0x5B8u
#define C1_JZ_VA        0x005BF907u   // 74 1C  jz short loc_5BF925

static const uint32_t k_call_sites[4] = {
    0x00425EC9u,   // sub_425E80 (generic, type in edi)
    0x004B6A24u,   // sub_4B69C0 (mark stale, type 1)
    0x005DEEB8u,   // sub_5DEE50 (card row read, type 1)
    0x006961D7u,   // sub_696170 (snapshot prewarm, type 1)
};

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
    if (n < 0 || n >= (int)sizeof(msg) - 3) n = (int)sizeof(msg) - 3;
    msg[n] = '\r';
    msg[n + 1] = '\n';
    msg[n + 2] = 0;
    if (!g_logpath[0]) { OutputDebugStringA(msg); return; }
    f = fopen(g_logpath, "ab");
    if (!f) return;
    fwrite(msg, 1, (size_t)n + 2, f);
    fclose(f);
}

static void log_open(void)
{
    char dir[MAX_PATH];
    char old[MAX_PATH];
    char* slash;
    g_dll_dir[0] = 0;
    g_logpath[0] = 0;
    if (!GetModuleFileNameA(g_self, dir, sizeof(dir))) return;
    slash = strrchr(dir, '\\');
    if (!slash) return;
    *(slash + 1) = 0;
    _snprintf(g_dll_dir, sizeof(g_dll_dir), "%s", dir);
    g_dll_dir[sizeof(g_dll_dir) - 1] = 0;
    _snprintf(g_logpath, sizeof(g_logpath), "%scardfix.log", g_dll_dir);
    g_logpath[sizeof(g_logpath) - 1] = 0;
    _snprintf(old, sizeof(old), "%scardfix.log.1", g_dll_dir);
    old[sizeof(old) - 1] = 0;
    CopyFileA(g_logpath, old, FALSE);
    DeleteFileA(g_logpath);
}

// ------------------------------------------------------------------- config
static int g_dry_run = 0;
static int g_fix_keys = 1;
static int g_fix_c1 = 1;
static uint32_t g_grace_ms = 5000u;
static uint32_t g_stats_s = 30u;
static int g_bot_cards = 1;
static int g_fix_slug = 1;
#define BOT_ROWS_MAX 600
static uint16_t g_bot_rows[BOT_ROWS_MAX];
static int g_bot_nrows = 0;
static char g_bot_rows_str[512] = "2-110,328,331-337,542-547";

// parse "2-110,328,331-337" into g_bot_rows (rows 1..1023, duplicates skipped)
static void parse_rows(const char* s)
{
    static uint8_t seen[1024];
    memset(seen, 0, sizeof(seen));
    g_bot_nrows = 0;
    while (*s) {
        char* end;
        long a, b, r;
        while (*s == ' ' || *s == ',' || *s == '\t') s++;
        if (!*s) break;
        a = strtol(s, &end, 10);
        if (end == s) { s++; continue; }
        s = end;
        b = a;
        while (*s == ' ') s++;
        if (*s == '-') {
            s++;
            b = strtol(s, &end, 10);
            if (end == s) b = a;
            s = end;
        }
        if (b < a) { r = a; a = b; b = r; }
        for (r = a; r <= b; r++) {
            if (r < 1 || r > 1023 || seen[r] || g_bot_nrows >= BOT_ROWS_MAX) continue;
            seen[r] = 1;
            g_bot_rows[g_bot_nrows++] = (uint16_t)r;
        }
    }
}

static void read_ini(void)
{
    char path[MAX_PATH];
    int v;
    if (!g_dll_dir[0]) return;
    _snprintf(path, sizeof(path), "%scardfix.ini", g_dll_dir);
    path[sizeof(path) - 1] = 0;
    g_dry_run = (int)GetPrivateProfileIntA("general", "dry_run", 0, path);
    g_fix_keys = (int)GetPrivateProfileIntA("fix", "fix_keys", 1, path);
    g_fix_c1 = (int)GetPrivateProfileIntA("fix", "fix_c1", 1, path);
    v = (int)GetPrivateProfileIntA("fix", "invalid_grace_ms", 5000, path);
    if (v < 0) v = 0;
    if (v > 600000) v = 600000;
    g_grace_ms = (uint32_t)v;
    v = (int)GetPrivateProfileIntA("general", "stats_interval_s", 30, path);
    if (v < 0) v = 0;
    if (v > 3600) v = 3600;
    g_stats_s = (uint32_t)v;
    g_bot_cards = (int)GetPrivateProfileIntA("bot_cards", "enabled", 1, path);
    g_fix_slug = (int)GetPrivateProfileIntA("fix", "fix_slug_leak", 1, path);
    GetPrivateProfileStringA("bot_cards", "rows", "2-110,328,331-337,542-547",
                             g_bot_rows_str, sizeof(g_bot_rows_str), path);
    parse_rows(g_bot_rows_str);
}

// --------------------------------------------------------------- memory I/O
static int safe_copy(void* dst, uint32_t va, uint32_t n)
{
    __try {
        memcpy(dst, (const void*)(uintptr_t)va, n);
        return 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 0;
    }
}

static int write_code(uint32_t va, const uint8_t* buf, uint32_t n)
{
    DWORD old = 0;
    if (!VirtualProtect((LPVOID)(uintptr_t)va, n, PAGE_EXECUTE_READWRITE, &old)) return 0;
    memcpy((void*)(uintptr_t)va, buf, n);
    VirtualProtect((LPVOID)(uintptr_t)va, n, old, &old);
    FlushInstructionCache(GetCurrentProcess(), (LPCVOID)(uintptr_t)va, n);
    return 1;
}

// ------------------------------------------------------------ the wrapper
typedef uint8_t* (__cdecl* alloc_fn)(int ctrl, uint32_t xlo, uint32_t xhi, int type);
static const alloc_fn g_orig_alloc = (alloc_fn)(uintptr_t)ALLOC_VA;

static volatile LONG g_n_redirect = 0;      // returned the existing ctrl -1 entry
static volatile LONG g_n_redirect_inv = 0;  //   ... while it was still invalid (within grace)
static volatile LONG g_n_grace_out = 0;     // ctrl -1 entry invalid too long -> original
static volatile LONG g_n_passthru = 0;      // type 1, ctrl != -1, no ctrl -1 entry -> original
static volatile LONG g_first_logged = 0;

static uint32_t g_inv_xlo[T1_COUNT], g_inv_xhi[T1_COUNT];
static DWORD g_inv_since[T1_COUNT];

static uint8_t* __cdecl alloc_wrapper(int ctrl, uint32_t xlo, uint32_t xhi, int type)
{
    if (type == 1 && ctrl != -1 && (xlo | xhi) != 0) {
        int i;
        for (i = 0; i < T1_COUNT; i++) {
            uint8_t* e = (uint8_t*)(uintptr_t)(T1_POOL_VA + (uint32_t)i * SLOT_SIZE);
            if (*(uint32_t*)(e + 0) != xlo || *(uint32_t*)(e + 4) != xhi || *(int32_t*)(e + 8) != -1)
                continue;
            if (*(uint32_t*)(e + 0x18) & 2u) {
                g_inv_since[i] = 0;
                InterlockedIncrement(&g_n_redirect);
                if (InterlockedExchange(&g_first_logged, 1) == 0)
                    log_line("first redirect: xuid=%08X%08X ctrl=%d -> slot %d (ctrl -1)", xhi, xlo, ctrl, i);
                return e;
            } else {
                DWORD now = GetTickCount();
                if (g_inv_since[i] == 0 || g_inv_xlo[i] != xlo || g_inv_xhi[i] != xhi) {
                    g_inv_xlo[i] = xlo;
                    g_inv_xhi[i] = xhi;
                    g_inv_since[i] = now ? now : 1;
                }
                if (now - g_inv_since[i] < g_grace_ms) {
                    InterlockedIncrement(&g_n_redirect);
                    InterlockedIncrement(&g_n_redirect_inv);
                    return e;
                }
                InterlockedIncrement(&g_n_grace_out);
                return g_orig_alloc(ctrl, xlo, xhi, type);
            }
        }
        InterlockedIncrement(&g_n_passthru);
    }
    return g_orig_alloc(ctrl, xlo, xhi, type);
}

// ------------------------------------------------------------ bot cards
// Replaces "row = clientNum % sub_5C08B0()" (0x5BF70C..0x5BF71E, 19 bytes) with
//   push edi (clientNum) ; push esi (entry) ; call bot_row ; add esp,8 ; nop x9
// Rows come from a list shuffled once per match. Seed = sv.checksumFeed ^
// sv.serverId ^ server start frame time (all written in SV_SpawnServer 0x469BC0,
// serverId/time also on map_restart 0x40B7C0) -> stable inside a match, new per match.
#define BOT_SITE_VA     0x005BF70Cu
#define SEED_A_VA       0x028E5FA4u
#define SEED_B_VA       0x028E5F48u
#define SEED_C_VA       0x028E5FA0u

static uint16_t g_shuf[BOT_ROWS_MAX];
static uint32_t g_shuf_seed = 0;
static int g_shuf_ready = 0;
static volatile LONG g_n_bot = 0;

static uint32_t xorshift32(uint32_t* s)
{
    uint32_t x = *s;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *s = x;
    return x;
}

static void __cdecl bot_row(uint8_t* entry, uint32_t client)
{
    uint32_t seed = *(volatile uint32_t*)(uintptr_t)SEED_A_VA ^
                    *(volatile uint32_t*)(uintptr_t)SEED_B_VA ^
                    *(volatile uint32_t*)(uintptr_t)SEED_C_VA;
    int n = g_bot_nrows;
    if (seed == 0) seed = 0x9E3779B9u;
    if (n <= 0) {   // cannot happen (patch is off when the list is empty); stay safe
        *(uint16_t*)(entry + 0x5B0) = 1;
        return;
    }
    if (!g_shuf_ready || seed != g_shuf_seed) {
        uint32_t s = seed;
        int i;
        memcpy(g_shuf, g_bot_rows, (size_t)n * sizeof(uint16_t));
        for (i = n - 1; i > 0; i--) {   // Fisher-Yates
            int j = (int)(xorshift32(&s) % (uint32_t)(i + 1));
            uint16_t t = g_shuf[i];
            g_shuf[i] = g_shuf[j];
            g_shuf[j] = t;
        }
        g_shuf_seed = seed;
        g_shuf_ready = 1;
        log_line("bot cards: new match seed 0x%08X, client 0..5 -> rows %u %u %u %u %u %u", seed,
                 g_shuf[0 % n], g_shuf[1 % n], g_shuf[2 % n], g_shuf[3 % n], g_shuf[4 % n], g_shuf[5 % n]);
    }
    *(uint16_t*)(entry + 0x5B0) = g_shuf[(client & 0xFFu) % (uint32_t)n];
    InterlockedIncrement(&g_n_bot);
}

// ------------------------------------------------------------ slug leak
#define CLEAR_CALL_VA   0x005E05EDu   // call _memset inside sub_5E05B0's pool loop
#define TYPE_COUNT      5

static volatile LONG g_n_clear = 0, g_n_dtor = 0;

static void* __cdecl clear_pool(void* dst, int val, size_t size)
{
    const uint32_t* tbl = (const uint32_t*)(uintptr_t)TYPE_TABLE_VA;   // {count,size,pool,ttl,dtor}
    int t;
    for (t = 0; t < TYPE_COUNT; t++) {
        const uint32_t* e = tbl + 5 * t;
        if (e[2] == (uint32_t)(uintptr_t)dst && e[4] != 0 && e[0] * e[1] == (uint32_t)size) {
            typedef void (__cdecl* dtor_fn)(void*);
            dtor_fn dtor = (dtor_fn)(uintptr_t)e[4];
            uint32_t i;
            for (i = 0; i < e[0]; i++) {
                dtor((uint8_t*)dst + i * e[1]);
                InterlockedIncrement(&g_n_dtor);
            }
            log_line("pool clear (sub_5E05B0): type %d, %u slots destructed before memset", t, e[0]);
            break;
        }
    }
    InterlockedIncrement(&g_n_clear);
    return memset(dst, val, size);
}

// ------------------------------------------------------------ patching
struct Patch {
    uint32_t va;
    uint32_t len;
    uint8_t orig[19];
    uint8_t repl[19];
    int written;
};

static Patch g_patches[7];
static int g_npatch = 0;
static int g_keys_active = 0, g_c1_active = 0, g_bot_active = 0, g_slug_active = 0;

static int verify_tables(char* why, int wl)
{
    uint32_t t1[5];
    if (!safe_copy(t1, TYPE_TABLE_VA + 20, sizeof(t1))) { _snprintf(why, wl, "type table unreadable"); return 0; }
    if (t1[0] != T1_COUNT || t1[1] != SLOT_SIZE || t1[2] != T1_POOL_VA) {
        _snprintf(why, wl, "type-1 entry changed {%u,0x%X,0x%08X}", t1[0], t1[1], t1[2]);
        return 0;
    }
    return 1;
}

static void apply_patches(void)
{
    char why[256] = "";
    int i;
    g_npatch = 0;

    if (!verify_tables(why, sizeof(why))) {
        log_line("ABORT: %s -> nothing written", why);
        return;
    }
    if (g_fix_keys) {
        for (i = 0; i < 4; i++) {
            Patch* p = &g_patches[g_npatch++];
            uint32_t site = k_call_sites[i];
            int32_t rel_old = (int32_t)(ALLOC_VA - (site + 5u));
            int32_t rel_new = (int32_t)((uint32_t)(uintptr_t)&alloc_wrapper - (site + 5u));
            memset(p, 0, sizeof(*p));
            p->va = site;
            p->len = 5;
            p->orig[0] = 0xE8; memcpy(p->orig + 1, &rel_old, 4);
            p->repl[0] = 0xE8; memcpy(p->repl + 1, &rel_new, 4);
        }
    }
    if (g_fix_c1) {
        Patch* p = &g_patches[g_npatch++];
        memset(p, 0, sizeof(*p));
        p->va = C1_JZ_VA;
        p->len = 2;
        p->orig[0] = 0x74; p->orig[1] = 0x1C;
        p->repl[0] = 0x90; p->repl[1] = 0x90;
    }
    if (g_bot_cards && g_bot_nrows > 0) {
        static const uint8_t bot_orig[19] = { 0xE8, 0x9F, 0x11, 0x00, 0x00,   // call sub_5C08B0
                                              0x8B, 0xC8, 0x8B, 0xC7, 0x99, 0xF7, 0xF9,   // mov/mov/cdq/idiv
                                              0x66, 0x89, 0x96, 0xB0, 0x05, 0x00, 0x00 }; // mov [esi+5B0h], dx
        Patch* p = &g_patches[g_npatch++];
        int32_t rel = (int32_t)((uint32_t)(uintptr_t)&bot_row - (BOT_SITE_VA + 2u + 5u));
        memset(p, 0, sizeof(*p));
        p->va = BOT_SITE_VA;
        p->len = 19;
        memcpy(p->orig, bot_orig, 19);
        memset(p->repl, 0x90, 19);
        p->repl[0] = 0x57;                       // push edi (clientNum)
        p->repl[1] = 0x56;                       // push esi (entry)
        p->repl[2] = 0xE8; memcpy(p->repl + 3, &rel, 4);   // call bot_row
        p->repl[7] = 0x83; p->repl[8] = 0xC4; p->repl[9] = 0x08;   // add esp, 8
    } else if (g_bot_cards) {
        log_line("bot_cards: row list empty -> bot card patch skipped");
    }
    if (g_fix_slug) {
        Patch* p = &g_patches[g_npatch++];
        static const uint8_t clr_orig[5] = { 0xE8, 0x6E, 0x29, 0x49, 0x00 };   // call _memset (0x00A72F60)
        int32_t rel = (int32_t)((uint32_t)(uintptr_t)&clear_pool - (CLEAR_CALL_VA + 5u));
        memset(p, 0, sizeof(*p));
        p->va = CLEAR_CALL_VA;
        p->len = 5;
        memcpy(p->orig, clr_orig, 5);
        p->repl[0] = 0xE8; memcpy(p->repl + 1, &rel, 4);
    }

    // phase 1: verify every site
    for (i = 0; i < g_npatch; i++) {
        uint8_t cur[19];
        Patch* p = &g_patches[i];
        if (!safe_copy(cur, p->va, p->len)) {
            log_line("ABORT: 0x%08X unreadable -> nothing written", p->va);
            return;
        }
        if (memcmp(cur, p->orig, p->len) != 0) {
            log_line("ABORT: 0x%08X bytes %02X %02X %02X %02X %02X differ from t6mp.exe -> nothing written",
                     p->va, cur[0], cur[1], p->len > 2 ? cur[2] : 0, p->len > 3 ? cur[3] : 0, p->len > 4 ? cur[4] : 0);
            return;
        }
        log_line("VERIFIED 0x%08X (%u bytes)", p->va, p->len);
    }
    if (g_dry_run) {
        log_line("dry_run=1 -> all %d sites verified, nothing written", g_npatch);
        return;
    }
    // phase 2: write, read back, roll back on any failure
    for (i = 0; i < g_npatch; i++) {
        uint8_t back[19];
        Patch* p = &g_patches[i];
        if (!write_code(p->va, p->repl, p->len) || !safe_copy(back, p->va, p->len) ||
            memcmp(back, p->repl, p->len) != 0) {
            int j;
            log_line("ABORT: write failed at 0x%08X -> rolling back", p->va);
            for (j = i; j >= 0; j--) {
                if (g_patches[j].written || j == i) write_code(g_patches[j].va, g_patches[j].orig, g_patches[j].len);
                g_patches[j].written = 0;
            }
            return;
        }
        p->written = 1;
        log_line("PATCHED 0x%08X", p->va);
    }
    g_keys_active = g_fix_keys;
    g_c1_active = g_fix_c1;
    g_bot_active = g_bot_cards && g_bot_nrows > 0;
    g_slug_active = g_fix_slug;
    if (g_keys_active || g_bot_active || g_slug_active) {
        // game code now calls into this DLL: pin it so it can never be unloaded
        HMODULE pinned = NULL;
        if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_PIN,
                               (LPCSTR)&alloc_wrapper, &pinned))
            log_line("module pinned");
        else
            log_line("WARN: module pin failed (err=%lu)", GetLastError());
    }
}

// ------------------------------------------------------------ stats thread
static HANDLE g_stop_event = NULL;
static HANDLE g_thread = NULL;

static DWORD WINAPI stats_thread(LPVOID param)
{
    LONG last[6] = { -1, -1, -1, -1, -1, -1 };
    (void)param;
    for (;;) {
        LONG cur[6];
        if (WaitForSingleObject(g_stop_event, g_stats_s * 1000u) == WAIT_OBJECT_0) break;
        cur[0] = g_n_redirect; cur[1] = g_n_redirect_inv; cur[2] = g_n_grace_out; cur[3] = g_n_passthru;
        cur[4] = g_n_bot; cur[5] = g_n_clear;
        if (memcmp(cur, last, sizeof(cur)) != 0) {
            log_line("stats t=%lu redirect=%ld (while_invalid=%ld) grace_out=%ld passthru=%ld bot_rows_set=%ld pool_clears=%ld",
                     (unsigned long)GetTickCount(), cur[0], cur[1], cur[2], cur[3], cur[4], cur[5]);
            memcpy(last, cur, sizeof(cur));
        }
    }
    return 0;
}

// ------------------------------------------------------------ plugin object
class CardFixPlugin final : public plutonium::sdk::plugin {
public:
    explicit CardFixPlugin(bool enabled) : enabled_(enabled) {}
    ~CardFixPlugin() override = default;

    const char* plugin_name() override { return "CardFix: calling card Hexed fix (one profile key per player + C1)"; }

    bool is_game_supported(plutonium::sdk::game game) override
    {
        return enabled_ && (game == plutonium::sdk::game::t6);
    }

    void on_startup(plutonium::sdk::iinterface* interface_ptr, plutonium::sdk::game game) override
    {
        (void)game;
        if (interface_ptr && interface_ptr->logging()) {
            char msg[160];
            _snprintf(msg, sizeof(msg), "[CardFix] keys=%s c1=%s bot_cards=%s (plugins\\cardfix.log)",
                      g_keys_active ? "on" : "off", g_c1_active ? "on" : "off", g_bot_active ? "on" : "off");
            msg[sizeof(msg) - 1] = 0;
            interface_ptr->logging()->info(msg);
        }
    }

    void on_shutdown() override
    {
        if (g_stop_event) SetEvent(g_stop_event);
        if (g_thread) {
            WaitForSingleObject(g_thread, 1500);
            CloseHandle(g_thread);
            g_thread = NULL;
        }
        log_line("final redirect=%ld (while_invalid=%ld) grace_out=%ld passthru=%ld bot_rows_set=%ld pool_clears=%ld slot_dtors=%ld",
                 g_n_redirect, g_n_redirect_inv, g_n_grace_out, g_n_passthru, g_n_bot, g_n_clear, g_n_dtor);
        log_line("---- cardfix shutdown ----");
    }

private:
    bool enabled_;
};

static CardFixPlugin* g_plugin = NULL;

PLUTONIUM_API plutonium::sdk::plugin* PLUTONIUM_CALLBACK on_initialize(void)
{
    if (!g_plugin) {
        const char* cmd = GetCommandLineA();
        log_line("---- cardfix start ----");
        parse_rows(g_bot_rows_str);   // defaults, in case the ini is missing
        read_ini();
        log_line("config: dry_run=%d fix_keys=%d fix_c1=%d invalid_grace_ms=%u stats_interval_s=%u bot_cards=%d",
                 g_dry_run, g_fix_keys, g_fix_c1, g_grace_ms, g_stats_s, g_bot_cards);
        if (cmd && (strstr(cmd, "t6zm") || strstr(cmd, "T6ZM"))) {
            log_line("t6zm detected -> skipped");
        } else {
            apply_patches();
        }
        log_line("status: fix_keys=%s fix_c1=%s fix_slug_leak=%s bot_cards=%s (%d rows: %s)", g_keys_active ? "ACTIVE" : "off",
                 g_c1_active ? "ACTIVE" : "off", g_slug_active ? "ACTIVE" : "off", g_bot_active ? "ACTIVE" : "off",
                 g_bot_nrows, g_bot_rows_str);
        if ((g_keys_active || g_bot_active || g_slug_active) && g_stats_s) {
            g_stop_event = CreateEventA(NULL, TRUE, FALSE, NULL);
            g_thread = CreateThread(NULL, 0, stats_thread, NULL, 0, NULL);
        }
        g_plugin = new CardFixPlugin(g_keys_active || g_c1_active || g_bot_active || g_slug_active);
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
        log_line("dll attached to pid %lu", GetCurrentProcessId());
    }
    return TRUE;
}
