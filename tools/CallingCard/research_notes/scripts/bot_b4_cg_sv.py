import sys
import idapro

db_path = sys.argv[1]
out_path = sys.argv[2]
idapro.open_database(db_path, True)

import ida_funcs
import ida_hexrays
import idautils

ida_hexrays.init_hexrays_plugin()
out = open(out_path, "w", encoding="utf-8")


def p(*args):
    print(*args, file=out)


def dump_decomp(ea, title, limit=12000):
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


dump_decomp(0x4E6320, "sub_4E6320 (writes dword_113F18C)")
dump_decomp(0x5AD270, "sub_5AD270 (writes dword_113F18C)")
dump_decomp(0x670590, "sub_670590 (SV_DirectConnect)")

out.close()
idapro.close_database(False)
