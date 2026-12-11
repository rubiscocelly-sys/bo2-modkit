// CardMon - Plutonium r5369 (t6mp LAN) V1 SDK plugin.
// STRICTLY READ-ONLY monitor for the calling card "Hexed" research
// (_modtools\CallingCard\README.md section 6-7). It never writes game memory,
// never calls VirtualProtect, never hooks. It only samples:
//   - public profile cache type 1 (18 slots x 0x5B8 @ 0x2F382B0)
//   - public profile cache type 2 (12 slots x 0x5B8 @ 0x2F33E08), summary
//   - emblem render queue (4 entries x 0x59C @ 0x11A9E58)
//   - emblem_slug render targets (18 x {handle, inuse} stride 8 @ 0x11AB4C8)
//   - profile updater frame counter dword_2F54420
// and writes plugins\cardmon.log when something changes.
// Addresses are for games\t6mp.exe (md5 e1950677...). A precheck compares 14
// code operands + the cache type table with expected values; on mismatch the
// monitor never starts. All comments are ASCII on purpose.

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <time.h>

#define PLUTONIUM_SDK_VERSION 1u
#include "untrusted/plutonium_sdk.hpp"

// ------------------------------------------------------------------ addresses
#define TYPE_TABLE_VA   0x01020AE0u   // {count,size,pool,ttl,dtor} x5
#define T1_POOL_VA      0x02F382B0u
#define T2_POOL_VA      0x02F33E08u
#define SLOT_SIZE       0x5B8u
#define T1_COUNT        18
#define T2_COUNT        12
#define PROFILE_DTOR_VA 0x0091A950u
#define QUEUE_VA        0x011A9E58u
#define QUEUE_STRIDE    0x59Cu
#define QUEUE_COUNT     4
#define SLUG_VA         0x011AB4C8u   // dword handle; byte inuse at +4
#define SLUG_COUNT      18
#define FRAME_CNT_VA    0x02F54420u

// slot field offsets
#define S_XUID_LO   0x000
#define S_XUID_HI   0x004
#define S_CTRL      0x008
#define S_FETCHT    0x010
#define S_ACCESST   0x014
#define S_FLAGS     0x018
#define S_REQ       0x5A0
#define S_SLUG      0x5A4
#define S_ROW       0x5B0
#define S_MAT       0x5B4
// queue entry offsets
#define Q_STATE     0x000
#define Q_REQ       0x008
#define Q_HANDLE    0x594
#define Q_CANCEL    0x598

struct CodeCheck { uint32_t va; uint32_t expect; };
static const CodeCheck k_code_checks[] = {
    { 0x006B7C24u, T1_POOL_VA },   // sub_6B7C00 push pool type1 (in game)
    { 0x006B7C6Fu, T1_POOL_VA },   // sub_6B7C00 push pool type1 (lobby)
    { 0x006B7C3Cu, T2_POOL_VA },
    { 0x006B7C87u, T2_POOL_VA },
    { 0x00523594u, QUEUE_VA },     // sub_523590 queue scan
    { 0x005235C1u, QUEUE_VA },
    { 0x005235A4u, SLUG_VA },      // sub_523590 queue end
    { 0x0051C994u, QUEUE_VA },     // sub_51C980 render consumer
    { 0x0051C9ACu, SLUG_VA },
    { 0x0051CAE8u, SLUG_VA + 4 },
    { 0x007E9076u, SLUG_VA + 4 },  // sub_7E9070 slug allocator
    { 0x007E9094u, SLUG_VA + 4 },
    { 0x007E90ADu, SLUG_VA },
    { 0x006EB088u, TYPE_TABLE_VA },// sub_6EB060 cache allocator
};

// ------------------------------------------------------------------ logging
static HMODULE g_self = NULL;
static char g_dll_dir[MAX_PATH];
static char g_logpath[MAX_PATH];
static long g_log_bytes = 0;
static long g_log_cap = 64L * 1024L * 1024L;
static int g_log_capped = 0;

static void log_line(const char* fmt, ...)
{
    char msg[1024];
    va_list ap;
    int n;
    FILE* f;

    if (g_log_capped) return;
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
    g_log_bytes += n + 2;
    if (g_log_bytes > g_log_cap) {
        const char* cap = "LOG CAP REACHED - monitor output stopped\r\n";
        fwrite(cap, 1, strlen(cap), f);
        g_log_capped = 1;
    }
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
    _snprintf(g_logpath, sizeof(g_logpath), "%scardmon.log", g_dll_dir);
    g_logpath[sizeof(g_logpath) - 1] = 0;
    _snprintf(old, sizeof(old), "%scardmon.log.1", g_dll_dir);
    old[sizeof(old) - 1] = 0;
    CopyFileA(g_logpath, old, FALSE);
    DeleteFileA(g_logpath);
}

// ------------------------------------------------------------------- config
static int g_enabled = 1;
static uint32_t g_interval_ms = 1000u;
static uint32_t g_heartbeat_s = 30u;
static int g_dump_t2 = 0;

static void read_ini(void)
{
    char path[MAX_PATH];
    int v;
    if (!g_dll_dir[0]) return;
    _snprintf(path, sizeof(path), "%scardmon.ini", g_dll_dir);
    path[sizeof(path) - 1] = 0;
    g_enabled = (int)GetPrivateProfileIntA("monitor", "enabled", 1, path);
    v = (int)GetPrivateProfileIntA("monitor", "interval_ms", 1000, path);
    if (v < 100) v = 100;
    if (v > 60000) v = 60000;
    g_interval_ms = (uint32_t)v;
    v = (int)GetPrivateProfileIntA("monitor", "heartbeat_s", 30, path);
    if (v < 0) v = 0;
    if (v > 3600) v = 3600;
    g_heartbeat_s = (uint32_t)v;
    g_dump_t2 = (int)GetPrivateProfileIntA("monitor", "dump_type2_slots", 0, path);
    v = (int)GetPrivateProfileIntA("monitor", "log_cap_mb", 64, path);
    if (v < 1) v = 1;
    if (v > 1024) v = 1024;
    g_log_cap = (long)v * 1024L * 1024L;
}

// --------------------------------------------------------------- safe reads
// Every read of game memory goes through SEH; nothing is ever written.
static int safe_copy(void* dst, uint32_t va, uint32_t n)
{
    __try {
        memcpy(dst, (const void*)(uintptr_t)va, n);
        return 1;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 0;
    }
}

static uint32_t safe_rd32(uint32_t va, int* ok)
{
    uint32_t v = 0;
    if (!safe_copy(&v, va, 4)) { if (ok) *ok = 0; return 0; }
    return v;
}

// copy a printable C string (max cap-1 chars) or return 0
static int safe_cstr(char* out, uint32_t va, int cap)
{
    int i;
    char buf[64];
    out[0] = 0;
    if (va < 0x10000u || cap <= 1) return 0;
    if (cap > (int)sizeof(buf)) cap = (int)sizeof(buf);
    if (!safe_copy(buf, va, (uint32_t)cap)) return 0;
    for (i = 0; i < cap - 1; i++) {
        unsigned char c = (unsigned char)buf[i];
        if (c == 0) break;
        if (c < 0x20 || c > 0x7E) return 0;
        out[i] = (char)c;
    }
    out[i] = 0;
    return i > 0;
}

// ------------------------------------------------------------- precheck
static int precheck(char* why, int whylen)
{
    size_t i;
    uint32_t tbl[10];
    for (i = 0; i < sizeof(k_code_checks) / sizeof(k_code_checks[0]); i++) {
        int ok = 1;
        uint32_t v = safe_rd32(k_code_checks[i].va, &ok);
        if (!ok) {
            _snprintf(why, whylen, "code 0x%08X unreadable", k_code_checks[i].va);
            return 0;
        }
        if (v != k_code_checks[i].expect) {
            _snprintf(why, whylen, "code 0x%08X = 0x%08X, expected 0x%08X",
                      k_code_checks[i].va, v, k_code_checks[i].expect);
            return 0;
        }
    }
    // type table entries 1 and 2
    if (!safe_copy(tbl, TYPE_TABLE_VA + 20, sizeof(tbl))) {
        _snprintf(why, whylen, "type table unreadable");
        return 0;
    }
    if (tbl[0] != T1_COUNT || tbl[1] != SLOT_SIZE || tbl[2] != T1_POOL_VA || tbl[4] != PROFILE_DTOR_VA ||
        tbl[5] != T2_COUNT || tbl[6] != SLOT_SIZE || tbl[7] != T2_POOL_VA || tbl[9] != PROFILE_DTOR_VA) {
        _snprintf(why, whylen,
                  "type table changed: t1={%u,0x%X,0x%08X,dtor 0x%08X} t2={%u,0x%X,0x%08X,dtor 0x%08X}",
                  tbl[0], tbl[1], tbl[2], tbl[4], tbl[5], tbl[6], tbl[7], tbl[9]);
        return 0;
    }
    why[0] = 0;
    return 1;
}

// ------------------------------------------------------------- snapshot
struct SlotSnap {
    uint32_t xlo, xhi;
    int32_t ctrl;
    uint32_t flags;
    uint32_t req, slug;
    uint16_t row;
    uint32_t mat;
    uint32_t fetcht, accesst;
};

struct Snap {
    int ok;
    uint32_t frame;
    SlotSnap t1[T1_COUNT];
    SlotSnap t2[T2_COUNT];
    uint32_t qstate[QUEUE_COUNT], qreq[QUEUE_COUNT], qhandle[QUEUE_COUNT];
    uint8_t qcancel[QUEUE_COUNT];
    uint32_t slug_handle[SLUG_COUNT];
    uint8_t slug_inuse[SLUG_COUNT];
};

static int read_slot(SlotSnap* s, uint32_t base)
{
    uint8_t hdr[0x1C];
    uint8_t tail[0x18];   // 0x5A0..0x5B8
    if (!safe_copy(hdr, base, sizeof(hdr))) return 0;
    if (!safe_copy(tail, base + S_REQ, sizeof(tail))) return 0;
    memcpy(&s->xlo, hdr + S_XUID_LO, 4);
    memcpy(&s->xhi, hdr + S_XUID_HI, 4);
    memcpy(&s->ctrl, hdr + S_CTRL, 4);
    memcpy(&s->fetcht, hdr + S_FETCHT, 4);
    memcpy(&s->accesst, hdr + S_ACCESST, 4);
    memcpy(&s->flags, hdr + S_FLAGS, 4);
    memcpy(&s->req, tail + (S_REQ - S_REQ), 4);
    memcpy(&s->slug, tail + (S_SLUG - S_REQ), 4);
    memcpy(&s->row, tail + (S_ROW - S_REQ), 2);
    memcpy(&s->mat, tail + (S_MAT - S_REQ), 4);
    return 1;
}

static void take_snap(Snap* sn)
{
    int i, ok = 1;
    memset(sn, 0, sizeof(*sn));
    sn->frame = safe_rd32(FRAME_CNT_VA, &ok);
    for (i = 0; i < T1_COUNT && ok; i++)
        ok = read_slot(&sn->t1[i], T1_POOL_VA + (uint32_t)i * SLOT_SIZE);
    for (i = 0; i < T2_COUNT && ok; i++)
        ok = read_slot(&sn->t2[i], T2_POOL_VA + (uint32_t)i * SLOT_SIZE);
    for (i = 0; i < QUEUE_COUNT && ok; i++) {
        uint32_t e = QUEUE_VA + (uint32_t)i * QUEUE_STRIDE;
        sn->qstate[i] = safe_rd32(e + Q_STATE, &ok);
        sn->qreq[i] = safe_rd32(e + Q_REQ, &ok);
        sn->qhandle[i] = safe_rd32(e + Q_HANDLE, &ok);
        if (ok) ok = safe_copy(&sn->qcancel[i], e + Q_CANCEL, 1);
    }
    for (i = 0; i < SLUG_COUNT && ok; i++) {
        sn->slug_handle[i] = safe_rd32(SLUG_VA + (uint32_t)i * 8u, &ok);
        if (ok) ok = safe_copy(&sn->slug_inuse[i], SLUG_VA + (uint32_t)i * 8u + 4u, 1);
    }
    sn->ok = ok;
}

static int slot_used(const SlotSnap* s) { return (s->xlo | s->xhi) != 0; }

// key fields only (times excluded, they change every frame)
static int slot_same(const SlotSnap* a, const SlotSnap* b)
{
    return a->xlo == b->xlo && a->xhi == b->xhi && a->ctrl == b->ctrl &&
           a->flags == b->flags && a->req == b->req && a->slug == b->slug &&
           a->row == b->row;
}

static int snap_same(const Snap* a, const Snap* b)
{
    int i;
    for (i = 0; i < T1_COUNT; i++) if (!slot_same(&a->t1[i], &b->t1[i])) return 0;
    for (i = 0; i < T2_COUNT; i++) if (!slot_same(&a->t2[i], &b->t2[i])) return 0;
    for (i = 0; i < QUEUE_COUNT; i++)
        if (a->qstate[i] != b->qstate[i] || a->qreq[i] != b->qreq[i] ||
            a->qcancel[i] != b->qcancel[i] || a->qhandle[i] != b->qhandle[i]) return 0;
    for (i = 0; i < SLUG_COUNT; i++)
        if (a->slug_inuse[i] != b->slug_inuse[i] || a->slug_handle[i] != b->slug_handle[i]) return 0;
    return 1;
}

struct Counts { int used, valid, hexed, pending, holding; };

static void count_slots(const SlotSnap* s, int n, Counts* c)
{
    int i;
    memset(c, 0, sizeof(*c));
    for (i = 0; i < n; i++) {
        if (!slot_used(&s[i])) continue;
        c->used++;
        if (s[i].flags & 2) c->valid++; else c->hexed++;
        if (s[i].req) c->pending++;
        if (s[i].slug) c->holding++;
    }
}

static void log_slot(const char* tag, int i, const SlotSnap* s, uint32_t now, int changed)
{
    char mat[48];
    char matbuf[64];
    if (safe_cstr(mat, s->mat, 40)) _snprintf(matbuf, sizeof(matbuf), "%s", mat);
    else _snprintf(matbuf, sizeof(matbuf), "0x%08X", s->mat);
    matbuf[sizeof(matbuf) - 1] = 0;
    log_line("  %s[%02d]%c xuid=%08X%08X c=%d fl=0x%03X%s row=%u mat=%s req=%u slug=0x%08X fetch_age=%ld acc_age=%ld",
             tag, i, changed ? '*' : ' ', s->xhi, s->xlo, s->ctrl, s->flags,
             (s->flags & 2) ? "" : " HEXED",
             (unsigned)s->row, matbuf, s->req, s->slug,
             s->fetcht ? (long)(now - s->fetcht) : -1L,
             s->accesst ? (long)(now - s->accesst) : -1L);
}

static void log_snap(const Snap* sn, const Snap* prev, int full, const char* why)
{
    Counts c1, c2;
    int i, slugs = 0, qfree = 0;
    char qs[96];
    char sm[SLUG_COUNT + 1];
    uint32_t now = (uint32_t)time(NULL);
    int qlen = 0;

    count_slots(sn->t1, T1_COUNT, &c1);
    count_slots(sn->t2, T2_COUNT, &c2);
    for (i = 0; i < SLUG_COUNT; i++) {
        sm[i] = sn->slug_inuse[i] ? '#' : '.';
        if (sn->slug_inuse[i]) slugs++;
    }
    sm[SLUG_COUNT] = 0;
    qs[0] = 0;
    for (i = 0; i < QUEUE_COUNT; i++) {
        if (sn->qstate[i] == 0) qfree++;
        qlen += _snprintf(qs + qlen, sizeof(qs) - (size_t)qlen, "%s%u:%u%s",
                          i ? " " : "", sn->qstate[i], sn->qreq[i], sn->qcancel[i] ? "x" : "");
        if (qlen >= (int)sizeof(qs)) { qlen = (int)sizeof(qs) - 1; break; }
    }
    qs[sizeof(qs) - 1] = 0;

    log_line("t=%lu %s frame=%u | t1 used=%d valid=%d HEXED=%d pend=%d hold=%d | t2 used=%d valid=%d pend=%d hold=%d"
             " | queue[state:req]=%s free=%d | slugs=%d/18 %s%s",
             (unsigned long)GetTickCount(), why, sn->frame,
             c1.used, c1.valid, c1.hexed, c1.pending, c1.holding,
             c2.used, c2.valid, c2.pending, c2.holding,
             qs, qfree, slugs, sm,
             (slugs == SLUG_COUNT && qfree == 0) ? " DEADLOCK_SUSPECT" : "");

    for (i = 0; i < T1_COUNT; i++) {
        int ch = prev ? !slot_same(&sn->t1[i], &prev->t1[i]) : 1;
        if (!slot_used(&sn->t1[i]) && !(prev && slot_used(&prev->t1[i]))) continue;
        if (full || ch) log_slot("t1", i, &sn->t1[i], now, ch && prev);
    }
    if (g_dump_t2) {
        for (i = 0; i < T2_COUNT; i++) {
            int ch = prev ? !slot_same(&sn->t2[i], &prev->t2[i]) : 1;
            if (!slot_used(&sn->t2[i]) && !(prev && slot_used(&prev->t2[i]))) continue;
            if (full || ch) log_slot("t2", i, &sn->t2[i], now, ch && prev);
        }
    }
}

// ------------------------------------------------------------- thread
static HANDLE g_stop_event = NULL;
static HANDLE g_thread = NULL;
static Snap g_cur, g_prev;

static DWORD WINAPI monitor_thread(LPVOID param)
{
    char why[256];
    int checked = 0, has_prev = 0, tries = 0;
    DWORD last_full = 0;
    (void)param;

    for (;;) {
        if (!checked) {
            if (precheck(why, sizeof(why))) {
                checked = 1;
                log_line("precheck OK: 14 code operands + type table match t6mp.exe; monitoring every %u ms",
                         g_interval_ms);
            } else if (++tries >= 30) {
                log_line("precheck FAILED (%s) -> monitor NOT started (game build changed?)", why);
                return 0;
            }
        } else {
            take_snap(&g_cur);
            if (g_cur.ok) {
                DWORD tick = GetTickCount();
                int hb = g_heartbeat_s && (tick - last_full) >= g_heartbeat_s * 1000u;
                if (!has_prev) {
                    log_snap(&g_cur, NULL, 1, "FIRST");
                    last_full = tick;
                } else if (!snap_same(&g_cur, &g_prev)) {
                    log_snap(&g_cur, &g_prev, 0, "CHANGE");
                } else if (hb) {
                    log_snap(&g_cur, &g_prev, 1, "HEARTBEAT");
                    last_full = tick;
                }
                g_prev = g_cur;
                has_prev = 1;
            }
        }
        if (WaitForSingleObject(g_stop_event, checked ? g_interval_ms : 1000u) == WAIT_OBJECT_0)
            break;
    }
    return 0;
}

// ------------------------------------------------------------ plugin object
static bool is_t6zm(void)
{
    const char* cmd = GetCommandLineA();
    return cmd && (strstr(cmd, "t6zm") || strstr(cmd, "T6ZM"));
}

class CardMonPlugin final : public plutonium::sdk::plugin {
public:
    explicit CardMonPlugin(bool enabled) : enabled_(enabled) {}
    ~CardMonPlugin() override = default;

    const char* plugin_name() override { return "CardMon: read-only calling card cache monitor"; }

    bool is_game_supported(plutonium::sdk::game game) override
    {
        return enabled_ && (game == plutonium::sdk::game::t6);
    }

    void on_startup(plutonium::sdk::iinterface* interface_ptr, plutonium::sdk::game game) override
    {
        (void)game;
        if (interface_ptr && interface_ptr->logging())
            interface_ptr->logging()->info(enabled_ ? "[CardMon] read-only monitor running (plugins\\cardmon.log)"
                                                    : "[CardMon] disabled");
    }

    void on_shutdown() override
    {
        if (g_stop_event) SetEvent(g_stop_event);
        if (g_thread) {
            WaitForSingleObject(g_thread, 1500);
            CloseHandle(g_thread);
            g_thread = NULL;
        }
        log_line("---- cardmon shutdown ----");
    }

private:
    bool enabled_;
};

static CardMonPlugin* g_plugin = NULL;

PLUTONIUM_API plutonium::sdk::plugin* PLUTONIUM_CALLBACK on_initialize(void)
{
    if (!g_plugin) {
        bool run = true;
        log_line("---- cardmon start (read-only) ----");
        read_ini();
        log_line("config: enabled=%d interval_ms=%u heartbeat_s=%u dump_type2_slots=%d log_cap_mb=%ld",
                 g_enabled, g_interval_ms, g_heartbeat_s, g_dump_t2, g_log_cap / (1024L * 1024L));
        if (is_t6zm()) {
            log_line("t6zm detected -> skipped");
            run = false;
        } else if (!g_enabled) {
            log_line("disabled in cardmon.ini");
            run = false;
        }
        if (run) {
            g_stop_event = CreateEventA(NULL, TRUE, FALSE, NULL);
            g_thread = CreateThread(NULL, 0, monitor_thread, NULL, 0, NULL);
            if (!g_thread) {
                log_line("monitor thread failed (err=%lu)", GetLastError());
                run = false;
            }
        }
        g_plugin = new CardMonPlugin(run);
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
