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


# 1. Xrefs to unk_2F43020 (0x2f43020)
p("=== XREFS to unk_2F43020 ===")
for ref in idautils.DataRefsTo(0x2F43020):
    f = ida_funcs.get_func(ref)
    p(f"  {ref:#08x} in {hex(f.start_ea) if f else 'no_func'}: {idc.generate_disasm_line(ref, 0)}")

# 2. Xrefs to dword_113F18C (0x113f18c) - first 30
p("\n=== XREFS to dword_113F18C ===")
refs_113f = list(idautils.DataRefsTo(0x113F18C))
p(f"total refs: {len(refs_113f)}")
for ref in refs_113f[:30]:
    f = ida_funcs.get_func(ref)
    p(f"  {ref:#08x} in {hex(f.start_ea) if f else 'no_func'}: {idc.generate_disasm_line(ref, 0)}")

# 3. Search strings for serverId / SpawnServer / Game Initialization / sv_mapname / match_start
p("\n=== STRINGS ===")
for s in idautils.Strings():
    st = str(s)
    low = st.lower()
    if any(k in low for k in ("sv_serverid", "spawnserver", "game initialization", "sv_mapname", "cg_init", "level.starttime", "serverid")):
        refs = [hex(r) for r in idautils.DataRefsTo(s.ea)]
        p(f"  {s.ea:#08x}: {st!r} -> refs: {' '.join(refs[:8])}")

out.close()
idapro.close_database(False)
