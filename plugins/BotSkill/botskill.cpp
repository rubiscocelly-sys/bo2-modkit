// BotSkill - Plutonium r5369 (t6mp LAN) V1 SDK plugin.
// Makes the engine-side bot dvars follow each bot's own difficulty:
//   bot_YawSpeed    (turn speed, read in sub_81F4A0 @ 0x0081F538)
//   bot_MaxFireTime (fire delay, read in sub_56EF00 @ 0x0056F147)
//   bot_MinFireTime (fire delay, read in sub_56EF00 @ 0x0056F157)
// Only the rel32 of those 3 "call Dvar_Get*" instructions is redirected to
// our stubs. Stubs know the bot from a register (esi = bot_t + 0x98 for yaw,
// edi = bot_t for fire time), map it to a client slot, read the slot's
// difficulty from dvar "bots17_diff_<slot>" (written by bots_17.gsc;
// 0..3 = easy/normal/hard/fu, anything else = not managed) and return the
// stock value of that difficulty. Unmanaged slot -> original Dvar_Get* call,
// i.e. exactly stock behaviour.
// Static RE: _modtools/BotEngineDiff/REPORT.md. All comments ASCII.

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>

#define PLUTONIUM_SDK_VERSION 1u
#include "untrusted/plutonium_sdk.hpp"

// ------------------------------------------------------------ exe addresses
#define VA_DVAR_FINDVAR    0x00563A70u  // dvar_t* __cdecl Dvar_FindVar(const char*)
#define VA_DVAR_GETINT     0x0044DFC0u  // int     __cdecl Dvar_GetInt(dvar_t*)
#define VA_DVAR_GETFLOAT   0x004645D0u  // float   __cdecl Dvar_GetFloat(dvar_t*)
#define VA_BOT_BASE_PTR    0x02366BB4u  // bot_t* array base (stride 0x510)
#define VA_DVAR_MINFIRE    0x021C4688u  // dvar_t* bot_MinFireTime
#define VA_DVAR_MAXFIRE    0x021C4690u  // dvar_t* bot_MaxFireTime
#define VA_DVAR_YAWSPEED   0x021C468Cu  // dvar_t* bot_YawSpeed
#define BOT_STRIDE         0x510u
#define BOT_SLOTS          18
#define NDIFF              4

typedef void* (__cdecl* dvar_findvar_t)(const char*);
typedef int   (__cdecl* dvar_getint_t)(void*);
typedef float (__cdecl* dvar_getfloat_t)(void*);

static const dvar_findvar_t  Dvar_FindVar  = (dvar_findvar_t)(uintptr_t)VA_DVAR_FINDVAR;
static const dvar_getint_t   Dvar_GetInt   = (dvar_getint_t)(uintptr_t)VA_DVAR_GETINT;
static const dvar_getfloat_t Dvar_GetFloat = (dvar_getfloat_t)(uintptr_t)VA_DVAR_GETFLOAT;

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
    _snprintf(g_logpath, sizeof(g_logpath), "%sbotskill.log", g_dll_dir);
    g_logpath[sizeof(g_logpath) - 1] = 0;
    DeleteFileA(g_logpath);
}

static bool is_t6zm_or_other(void)
{
    const char* cmd = GetCommandLineA();
    char low[2048];
    size_t i;
    if (!cmd) return false;
    for (i = 0; cmd[i] && i < sizeof(low) - 1; i++) low[i] = (char)tolower((unsigned char)cmd[i]);
    low[i] = 0;
    return strstr(low, "t6zm") || strstr(low, "iw5") || strstr(low, "t4mp") || strstr(low, "t4zm") ||
           strstr(low, "t5mp") || strstr(low, "t5zm");
}

// ------------------------------------------------------------------- config
// Index 0..3 = easy / normal / hard / fu. Defaults = stock _bot.gsc
// bot_set_difficulty(); easy does not set bot_YawSpeed in stock, so it would
// inherit whatever was last set - we use the registered default 1.0.
static float g_yaw[NDIFF]     = { 1.0f, 1.2f, 1.4f, 2.0f };
static int   g_minfire[NDIFF] = { 900, 600, 400, 100 };
static int   g_maxfire[NDIFF] = { 1000, 800, 600, 250 };
static int   g_enable_yaw = 1;
static int   g_enable_fire = 1;
static int   g_dry_run = 0;

static const char* DIFF_NAMES[NDIFF] = { "easy", "normal", "hard", "fu" };

static void read_ini(void)
{
    char path[MAX_PATH];
    char buf[64];
    int i;
    if (!g_dll_dir[0]) return;
    _snprintf(path, sizeof(path), "%sbotskill.ini", g_dll_dir);
    path[sizeof(path) - 1] = 0;

    g_dry_run = (int)GetPrivateProfileIntA("general", "dry_run", 0, path);
    g_enable_yaw = (int)GetPrivateProfileIntA("general", "yawspeed", 1, path);
    g_enable_fire = (int)GetPrivateProfileIntA("general", "firetime", 1, path);
    for (i = 0; i < NDIFF; i++) {
        char def[32];
        float f;
        int v;
        _snprintf(def, sizeof(def), "%.3f", g_yaw[i]);
        GetPrivateProfileStringA(DIFF_NAMES[i], "yawspeed", def, buf, sizeof(buf), path);
        f = (float)atof(buf);
        if (f > 0.0f && f <= 10.0f) g_yaw[i] = f;
        v = (int)GetPrivateProfileIntA(DIFF_NAMES[i], "minfiretime", g_minfire[i], path);
        if (v >= 0 && v <= 2000) g_minfire[i] = v;
        v = (int)GetPrivateProfileIntA(DIFF_NAMES[i], "maxfiretime", g_maxfire[i], path);
        if (v >= 0 && v <= 2000) g_maxfire[i] = v;
        if (g_maxfire[i] < g_minfire[i]) g_maxfire[i] = g_minfire[i];
    }
}

// ------------------------------------------------------------ per-slot diff
// dvar_t* cache per slot; dvars persist for the process once GSC creates them.
static void* g_slot_dvar[BOT_SLOTS];
static DWORD g_slot_next_lookup[BOT_SLOTS];
static volatile LONG g_hits[3];      // yaw, maxfire, minfire overrides served
static int g_logged_slot[BOT_SLOTS]; // last logged diff per slot (+1), for change logging

// Returns 0..3 or -1 (not managed).
static int slot_diff(int slot)
{
    void* dv = g_slot_dvar[slot];
    int v;
    if (!dv) {
        DWORD now = GetTickCount();
        char name[32];
        if ((LONG)(now - g_slot_next_lookup[slot]) < 0) return -1;
        g_slot_next_lookup[slot] = now + 1000; // retry at most once a second
        _snprintf(name, sizeof(name), "bots17_diff_%d", slot);
        name[sizeof(name) - 1] = 0;
        dv = Dvar_FindVar(name);
        if (!dv) return -1;
        g_slot_dvar[slot] = dv;
    }
    v = Dvar_GetInt(dv);
    if (v < 0 || v >= NDIFF) v = -1;
    if (g_logged_slot[slot] != v + 1) {
        g_logged_slot[slot] = v + 1;
        if (v >= 0)
            log_line("slot %d -> %s (yaw %.2f, fire %d-%d)", slot, DIFF_NAMES[v], g_yaw[v], g_minfire[v], g_maxfire[v]);
        else
            log_line("slot %d -> unmanaged (stock dvars)", slot);
    }
    return v;
}

static int bot_slot(uint32_t bot)
{
    uint32_t base = *(const volatile uint32_t*)(uintptr_t)VA_BOT_BASE_PTR;
    uint32_t off;
    if (!base || bot < base) return -1;
    off = bot - base;
    if (off % BOT_STRIDE) return -1;
    off /= BOT_STRIDE;
    if (off >= BOT_SLOTS) return -1;
    return (int)off;
}

// ---------------------------------------------------------------- hook impl
extern "C" float __cdecl botskill_yaw_impl(void* dvar, uint32_t esi_val)
{
    int slot = bot_slot(esi_val - 0x98u);
    if (slot >= 0) {
        int d = slot_diff(slot);
        if (d >= 0) {
            InterlockedIncrement(&g_hits[0]);
            return g_yaw[d];
        }
    }
    return Dvar_GetFloat(dvar);
}

extern "C" int __cdecl botskill_fire_impl(void* dvar, uint32_t edi_val)
{
    int slot = bot_slot(edi_val);
    if (slot >= 0) {
        int d = slot_diff(slot);
        if (d >= 0) {
            uint32_t dv = (uint32_t)(uintptr_t)dvar;
            if (dv == *(const uint32_t*)(uintptr_t)VA_DVAR_MAXFIRE) {
                InterlockedIncrement(&g_hits[1]);
                return g_maxfire[d];
            }
            if (dv == *(const uint32_t*)(uintptr_t)VA_DVAR_MINFIRE) {
                InterlockedIncrement(&g_hits[2]);
                return g_minfire[d];
            }
        }
    }
    return Dvar_GetInt(dvar);
}

// Stubs replace "call Dvar_GetFloat/GetInt". On entry [esp] = return addr,
// [esp+4] = dvar_t*. Caller-saved eax/ecx/edx may be clobbered, as the
// original callee does; esi/edi/ebx/ebp are preserved by the cdecl impl.
static __declspec(naked) void stub_yaw(void)
{
    __asm {
        push esi
        push dword ptr [esp + 8]
        call botskill_yaw_impl
        add esp, 8
        ret
    }
}

static __declspec(naked) void stub_fire(void)
{
    __asm {
        push edi
        push dword ptr [esp + 8]
        call botskill_fire_impl
        add esp, 8
        ret
    }
}

// ------------------------------------------------------------------ patching
struct Site {
    const char* name;
    uint32_t verify_va;      // start of verified window
    uint8_t  verify[24];
    int      verify_len;
    uint32_t call_va;        // E8 rel32 instruction
    uint32_t orig_target;
    void   (*stub)(void);
    int*     enabled;
};

// Context windows include the instruction(s) that load the register we read,
// where they are close; the register provenance further away is checked in
// g_reg_checks below.
static Site g_sites[] = {
    { "bot_YawSpeed", 0x0081F530u,
      { 0x8B,0x0D,0x8C,0x46,0x1C,0x02, 0x57, 0x51, 0xE8,0x93,0x50,0xC4,0xFF, 0xD9,0x5C,0x24,0x10 }, 17,
      0x0081F538u, VA_DVAR_GETFLOAT, stub_yaw, &g_enable_yaw },
    { "bot_MaxFireTime", 0x0056F141u,
      { 0xA1,0x90,0x46,0x1C,0x02, 0x50, 0xE8,0x74,0xEE,0xED,0xFF, 0x8B,0x0D,0x88,0x46,0x1C,0x02 }, 17,
      0x0056F147u, VA_DVAR_GETINT, stub_fire, &g_enable_fire },
    { "bot_MinFireTime", 0x0056F14Cu,
      { 0x8B,0x0D,0x88,0x46,0x1C,0x02, 0x83,0xC4,0x04, 0x50, 0x51, 0xE8,0x64,0xEE,0xED,0xFF, 0x83,0xC4,0x04 }, 19,
      0x0056F157u, VA_DVAR_GETINT, stub_fire, &g_enable_fire },
};
#define NSITES ((int)(sizeof(g_sites) / sizeof(g_sites[0])))

struct RegCheck {
    const char* what;
    uint32_t va;
    uint8_t bytes[16];
    int len;
};

static const RegCheck g_reg_checks[] = {
    // sub_56EF00: edi = slot * 0x510 + [0x02366BB4]
    { "56EF00 edi=bot_t", 0x0056EFD9u, { 0x8B,0xFB, 0x69,0xFF,0x10,0x05,0x00,0x00, 0x03,0x3D,0xB4,0x6B,0x36,0x02 }, 14 },
    // sub_4775E0: eax = esi(bot_t) + 0x98, then call sub_81F7A0
    { "4775E0 lea eax,[esi+98h]", 0x00477627u, { 0x8D,0x86,0x98,0x00,0x00,0x00 }, 6 },
    // sub_81F7A0: esi = eax; only esi write before the call to sub_81F4A0
    { "81F7A0 mov esi,eax", 0x0081F7C4u, { 0x8B,0xF0 }, 2 },
    { "81F7A0 call 81F4A0", 0x0081FA39u, { 0xE8,0x62,0xFA,0xFF,0xFF }, 5 },
    // engine helpers we call
    { "Dvar_FindVar", VA_DVAR_FINDVAR, { 0x8B,0x44,0x24,0x04,0x85,0xC0,0x74,0x0A,0x80,0x38,0x00 }, 11 },
    { "Dvar_GetInt", VA_DVAR_GETINT, { 0x8B,0x44,0x24,0x04,0x85,0xC0,0x75,0x01,0xC3,0x8B,0x48,0x10 }, 12 },
    { "Dvar_GetFloat", VA_DVAR_GETFLOAT, { 0x8B,0x44,0x24,0x04,0x85,0xC0,0x75,0x03,0xD9,0xEE,0xC3 }, 11 },
};
#define NREGCHECKS ((int)(sizeof(g_reg_checks) / sizeof(g_reg_checks[0])))

static bool readable(uint32_t va, int n)
{
    MEMORY_BASIC_INFORMATION mbi;
    if (VirtualQuery((LPCVOID)(uintptr_t)va, &mbi, sizeof(mbi)) != sizeof(mbi)) return false;
    if (mbi.State != MEM_COMMIT) return false;
    if (mbi.Protect & (PAGE_GUARD | PAGE_NOACCESS)) return false;
    return (uint32_t)(uintptr_t)mbi.BaseAddress + (uint32_t)mbi.RegionSize >= va + (uint32_t)n;
}

static bool match(uint32_t va, const uint8_t* b, int n, const char* what)
{
    if (!readable(va, n)) {
        log_line("ABORT: %s @0x%08X not readable", what, va);
        return false;
    }
    if (memcmp((const void*)(uintptr_t)va, b, (size_t)n) != 0) {
        char hex[3 * 32 + 1];
        int i, m = n > 32 ? 32 : n;
        for (i = 0; i < m; i++) sprintf(hex + i * 3, "%02x ", ((const uint8_t*)(uintptr_t)va)[i]);
        log_line("ABORT: %s @0x%08X bytes differ: %s", what, va, hex);
        return false;
    }
    return true;
}

static bool write_rel32(uint32_t call_va, uint32_t target)
{
    DWORD old = 0;
    int32_t rel = (int32_t)(target - (call_va + 5u));
    if (!VirtualProtect((LPVOID)(uintptr_t)(call_va + 1u), 4, PAGE_EXECUTE_READWRITE, &old)) return false;
    *(volatile int32_t*)(uintptr_t)(call_va + 1u) = rel;
    VirtualProtect((LPVOID)(uintptr_t)(call_va + 1u), 4, old, &old);
    FlushInstructionCache(GetCurrentProcess(), (LPCVOID)(uintptr_t)call_va, 5);
    return true;
}

static int g_active = 0;
static int g_patched[NSITES];

static void apply(void)
{
    int i;
    // Phase 1: verify everything before writing anything.
    for (i = 0; i < NREGCHECKS; i++) {
        if (!match(g_reg_checks[i].va, g_reg_checks[i].bytes, g_reg_checks[i].len, g_reg_checks[i].what)) return;
    }
    for (i = 0; i < NSITES; i++) {
        Site* s = &g_sites[i];
        uint32_t cur_target;
        if (!match(s->verify_va, s->verify, s->verify_len, s->name)) return;
        cur_target = s->call_va + 5u + (uint32_t)*(const int32_t*)(uintptr_t)(s->call_va + 1u);
        if (*(const uint8_t*)(uintptr_t)s->call_va != 0xE8 || cur_target != s->orig_target) {
            log_line("ABORT: %s call @0x%08X targets 0x%08X, expected 0x%08X", s->name, s->call_va, cur_target, s->orig_target);
            return;
        }
    }
    log_line("verify OK: %d register/helper checks + %d call sites match stock t6mp", NREGCHECKS, NSITES);

    if (g_dry_run) {
        log_line("dry_run=1: nothing written");
        return;
    }

    // Phase 2: redirect rel32 of each enabled site; roll back on failure.
    for (i = 0; i < NSITES; i++) {
        Site* s = &g_sites[i];
        uint32_t stub = (uint32_t)(uintptr_t)s->stub;
        if (!*s->enabled) {
            log_line("  %-16s @0x%08X disabled in ini", s->name, s->call_va);
            continue;
        }
        if (!write_rel32(s->call_va, stub)) {
            int k;
            log_line("ABORT: VirtualProtect failed at %s (err=%lu), rolling back", s->name, GetLastError());
            for (k = 0; k < i; k++) {
                if (g_patched[k]) write_rel32(g_sites[k].call_va, g_sites[k].orig_target);
                g_patched[k] = 0;
            }
            return;
        }
        g_patched[i] = 1;
        log_line("  %-16s @0x%08X call 0x%08X -> stub 0x%08X OK", s->name, s->call_va, s->orig_target, stub);
    }
    g_active = 1;
}

static void unpatch(void)
{
    int i;
    for (i = 0; i < NSITES; i++) {
        if (g_patched[i]) {
            write_rel32(g_sites[i].call_va, g_sites[i].orig_target);
            g_patched[i] = 0;
        }
    }
}

// ------------------------------------------------------------ plugin object
class BotSkillPlugin final : public plutonium::sdk::plugin {
public:
    explicit BotSkillPlugin(bool enabled) : enabled_(enabled) {}
    ~BotSkillPlugin() override = default;

    const char* plugin_name() override
    {
        return "BotSkill: per-bot bot_YawSpeed / bot_Min|MaxFireTime from bots17_diff_<slot>";
    }

    bool is_game_supported(plutonium::sdk::game game) override
    {
        return enabled_ && (game == plutonium::sdk::game::t6);
    }

    void on_startup(plutonium::sdk::iinterface* interface_ptr, plutonium::sdk::game game) override
    {
        (void)game;
        if (interface_ptr && interface_ptr->logging()) {
            if (g_active)
                interface_ptr->logging()->info("[BotSkill] active (see botskill.log)");
            else
                interface_ptr->logging()->warn("[BotSkill] inactive (see botskill.log)");
        }
    }

    void on_shutdown() override
    {
        log_line("served overrides: yaw=%ld maxfire=%ld minfire=%ld", g_hits[0], g_hits[1], g_hits[2]);
        unpatch();
        log_line("---- botskill shutdown ----");
    }

private:
    bool enabled_;
};

static BotSkillPlugin* g_plugin = NULL;

PLUTONIUM_API plutonium::sdk::plugin* PLUTONIUM_CALLBACK on_initialize(void)
{
    if (!g_plugin) {
        log_line("---- botskill start ----");
        if (is_t6zm_or_other()) {
            log_line("not t6mp -> SKIPPED");
            g_plugin = new BotSkillPlugin(false);
            return g_plugin;
        }
        read_ini();
        {
            int i;
            log_line("config: dry_run=%d yawspeed=%d firetime=%d", g_dry_run, g_enable_yaw, g_enable_fire);
            for (i = 0; i < NDIFF; i++)
                log_line("  %-6s yaw=%.2f fire=%d-%d", DIFF_NAMES[i], g_yaw[i], g_minfire[i], g_maxfire[i]);
        }
        apply();
        log_line("status: %s", g_active ? "active" : "inactive (stock behaviour)");
        g_plugin = new BotSkillPlugin(true);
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
    }
    return TRUE;
}
