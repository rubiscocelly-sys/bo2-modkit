import sys
import idapro

db_path = sys.argv[1]
out_path = sys.argv[2]
idapro.open_database(db_path, True)

import ida_bytes
import ida_funcs
import ida_hexrays
import idautils
import idc

ida_hexrays.init_hexrays_plugin()
out = open(out_path, "w", encoding="utf-8")


def p(*args):
    print(*args, file=out)


def dump_decomp(ea, title, limit=10000):
    p(f"\n=== DECOMP {title} ({ea:#x}) ===")
    f = ida_funcs.get_func(ea)
    fea = f.start_ea if f else ea
    callers = sorted({ida_funcs.get_func(x).start_ea for x in idautils.CodeRefsTo(fea, 0) if ida_funcs.get_func(x)})
    p(f"callers ({len(callers)}): " + " ".join(hex(c) for c in callers[:30]))
    try:
        txt = str(ida_hexrays.decompile(fea))
        p(txt if len(txt) < limit else txt[:limit] + "\n...TRUNC")
    except Exception as e:
        p(f"decomp fail: {e}")


# 1. Check callers of sub_454410 (CL_GetConfigString) - especially with arg 0 or 1
p("=== Callers of sub_454410 (CL_GetConfigString) ===")
callers_454410 = sorted({ida_funcs.get_func(x).start_ea for x in idautils.CodeRefsTo(0x454410, 0) if ida_funcs.get_func(x)})
p(f"count={len(callers_454410)}: " + " ".join(hex(c) for c in callers_454410[:40]))

# 2. Search for "gametime" or "levelStartTime" or "serverId" or "sv_serverid" (case-insensitive)
for pat_str in ("sv_serverid", "serverId", "gameStartTime", "levelStartTime", "map_restart"):
    hex_pat = " ".join(f"{ord(c):02x}" for c in pat_str)
    ea = 0x400000
    while ea < 0x1000000:
        ea = ida_bytes.find_bytes(hex_pat, ea, range_end=0x1000000)
        if ea == idc.BADADDR:
            break
        refs = [hex(r) for r in idautils.DataRefsTo(ea)]
        if refs:
            p(f"String {pat_str!r} @ {ea:#08x} -> refs: {' '.join(refs[:8])}")
            for r in list(idautils.DataRefsTo(ea))[:2]:
                f = ida_funcs.get_func(r)
                if f:
                    dump_decomp(f.start_ea, f"str_{pat_str}_{f.start_ea:#x}", limit=6000)
        ea += len(pat_str)

# 3. Check sub_529AC0 callers
f529 = ida_funcs.get_func(0x529AC0)
if f529:
    c529 = sorted({ida_funcs.get_func(x).start_ea for x in idautils.CodeRefsTo(f529.start_ea, 0) if ida_funcs.get_func(x)})
    p(f"\nsub_529AC0 callers: {' '.join(hex(c) for c in c529)}")

# 4. Check sub_49FCE0 / sub_67A8E0 (callers of sub_5199C0 CG_Shutdown)
dump_decomp(0x67A8E0, "sub_67A8E0 (caller of CG_Shutdown 0x5199c0)", limit=6000)

out.close()
idapro.close_database(False)
