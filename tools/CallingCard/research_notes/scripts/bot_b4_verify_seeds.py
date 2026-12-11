import sys
import idapro

db_path = sys.argv[1]
out_path = sys.argv[2]
idapro.open_database(db_path, True)

import ida_funcs
import ida_hexrays
import idautils
import idc

ida_hexrays.init_hexrays_plugin()
out = open(out_path, "w", encoding="utf-8")


def p(*args):
    print(*args, file=out)


for name, ea in [("dword_28E5F48 (sv.serverId)", 0x28E5F48),
                 ("dword_28E5FA4 (sv.checksumFeed)", 0x28E5FA4),
                 ("dword_28E5FA0 (sv_startFrameTime)", 0x28E5FA0)]:
    p(f"\n=== XREFS to {name} ({ea:#x}) ===")
    for ref in list(idautils.DataRefsTo(ea))[:20]:
        f = ida_funcs.get_func(ref)
        p(f"  {ref:#08x} in {hex(f.start_ea) if f else 'no_func'}: {idc.generate_disasm_line(ref, 0)}")

# Also check 0x8540ac (map_restart)
p("\n=== DECOMP 0x8540ac (map_restart) ===")
f = ida_funcs.get_func(0x8540AC)
if f:
    try:
        p(str(ida_hexrays.decompile(f.start_ea))[:6000])
    except Exception as e:
        p(f"decomp fail: {e}")

out.close()
idapro.close_database(False)
