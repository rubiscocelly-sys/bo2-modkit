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


dump_decomp(0x7ED840, "sub_7ED840 (caller of sub_5AD270)")
dump_decomp(0x5199C0, "sub_5199C0 (caller of sub_4E6320)")

# Check writes to dword_291C0B0 (svs.time) and nearby globals
p("\n=== XREFS to dword_291C0B0 ===")
for ref in list(idautils.DataRefsTo(0x291C0B0))[:30]:
    f = ida_funcs.get_func(ref)
    p(f"  {ref:#08x} in {hex(f.start_ea) if f else 'no_func'}: {idc.generate_disasm_line(ref, 0)}")

# Check writes to dword_113F168 (cgs?)
p("\n=== XREFS to dword_113F168 (first 25) ===")
for ref in list(idautils.DataRefsTo(0x113F168))[:25]:
    f = ida_funcs.get_func(ref)
    p(f"  {ref:#08x} in {hex(f.start_ea) if f else 'no_func'}: {idc.generate_disasm_line(ref, 0)}")

out.close()
idapro.close_database(False)
