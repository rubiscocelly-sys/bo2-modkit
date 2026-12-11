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


# 1. sub_567210 (populates +0xE4B0 for sub_5C08B0)
dump_decomp(0x567210, "sub_567210 (emblemsOrBackings background parser)")

# 2. setupPlayerEmblemServer table entry @ 0xc8dff8
p("\n=== 0xc8dff8 (setupPlayerEmblemServer) ===")
for ea in range(0xC8DFF0, 0xC8E018, 4):
    val = ida_bytes.get_dword(ea)
    p(f"  {ea:#08x}: {val:#08x}")

# Check who sets a2 + 184 (0xB8) for sub_98C380
# Also decompile 0x4f35f0 (caller of sub_5E05B0)
dump_decomp(0x4F35F0, "sub_4F35F0 (caller of sub_5E05B0)")

# 3. Search strings for serverid / SpawnServer / CG_Init / levelStartTime / match
p("\n=== STRINGS for B4 seed candidates ===")
for s in idautils.Strings():
    st = str(s)
    low = st.lower()
    if any(k in low for k in ("sv_serverid", "sv_spawnserver", "cg_init", "map_restart", "sessionid", "start_time")):
        refs = [hex(r) for r in idautils.DataRefsTo(s.ea)]
        if refs:
            p(f"  {s.ea:#08x}: {st!r} -> refs: {' '.join(refs[:8])}")

out.close()
idapro.close_database(False)
