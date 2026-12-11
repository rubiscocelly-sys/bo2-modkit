import sys, idapro
idapro.open_database(sys.argv[1], True)
import idaapi, idautils, ida_bytes, ida_hexrays, idc, ida_funcs, ida_name
out = open(sys.argv[2], 'w', encoding='utf-8')
def p(*a): print(*a, file=out)
def s(ea):
    v = idc.get_strlit_contents(ea, -1, 0)
    return v.decode('latin1') if v else None
p("== table around 0xd60f64")
for ea in range(0xd60f64-0x30, 0xd60f64+0x34, 4):
    v = ida_bytes.get_dword(ea)
    p(f"{ea:#x}: {v:#x} {s(v)!r} {ida_name.get_name(v)}")
p("== xrefs to table start region")
for ea in range(0xd60f64-0x400, 0xd60f64, 4):
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        if f: p(f"  {ea:#x} <- {x.frm:#x} in {f.start_ea:#x} {ida_name.get_name(f.start_ea)}")
ida_hexrays.init_hexrays_plugin()
for fea in (0x6268b0,0x8bece0,0x972a80,0x982490):
    try:
        c = ida_hexrays.decompile(fea)
        txt = str(c)
        p(f"\n===== {fea:#x} {ida_name.get_name(fea)} ({len(txt)} chars)")
        p(txt if len(txt)<9000 else txt[:9000]+"\n...TRUNC")
    except Exception as e:
        p(f"decomp fail {fea:#x}: {e}")
idapro.close_database(False)
