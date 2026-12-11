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


def dump_decomp(ea, title, limit=8000):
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


# 1. Check setupPlayerEmblemServer (0x62a1e0) and sub_98C380 callers
dump_decomp(0x62A1E0, "setupPlayerEmblemServer (0x62a1e0)")
p("\n=== Callers of sub_98C380 (0x98c380) ===")
for ref in idautils.CodeRefsTo(0x98C380, 0):
    f = ida_funcs.get_func(ref)
    p(f"  {ref:#08x} in {hex(f.start_ea) if f else 'no_func'}")

# 2. Search strings for G_InitGame / SV_SpawnServer / CG_Init / serverId
p("\n=== STRINGS for server/game init ===")
for s in idautils.Strings():
    st = str(s)
    if any(k in st for k in ("------- Game Initialization -------", "gamename: ", "sv_serverid", "SV_SpawnServer", "CG_Init", "G_InitGame")):
        refs = [hex(r) for r in idautils.DataRefsTo(s.ea)]
        p(f"  {s.ea:#08x}: {st!r} -> refs: {' '.join(refs[:8])}")

# 3. Check 0x8540ac (map_restart) and 0x705300 (called in sub_5BF5C0)
dump_decomp(0x705300, "sub_705300")

out.close()
idapro.close_database(False)
