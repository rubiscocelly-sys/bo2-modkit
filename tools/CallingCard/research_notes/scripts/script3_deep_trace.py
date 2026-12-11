import sys, idapro

db_path = sys.argv[1]
out_path = sys.argv[2]

idapro.open_database(db_path, True)

import idaapi, idautils, ida_bytes, ida_hexrays, ida_funcs, ida_name, idc

ida_hexrays.init_hexrays_plugin()
out = open(out_path, "w", encoding="utf-8")

def p(*args):
    print(*args, file=out)

def dump_func(ea, max_len=14000):
    f = ida_funcs.get_func(ea)
    fea = f.start_ea if f else ea
    name = ida_name.get_name(fea)
    callers = sorted({
        ida_funcs.get_func(x).start_ea
        for x in idautils.CodeRefsTo(fea, 0)
        if ida_funcs.get_func(x)
    })
    p(f"\n==================== FUNC {fea:#x} ({name}) ====================")
    p(f"callers ({len(callers)}): {' '.join(hex(c) for c in callers[:40])}")
    if f:
        strs = []
        for item_ea in idautils.FuncItems(f.start_ea):
            for dr in idautils.DataRefsFrom(item_ea):
                sval = idc.get_strlit_contents(dr, -1, 0)
                if sval:
                    try:
                        strs.append((item_ea, dr, sval.decode("latin1")))
                    except Exception:
                        pass
        if strs:
            p("strings:")
            for iea, dr, sv in strs[:25]:
                p(f"  {iea:#x}: {sv!r}")
    try:
        c = ida_hexrays.decompile(fea)
        txt = str(c)
        p(txt if len(txt) <= max_len else txt[:max_len] + "\n...TRUNC")
    except Exception as e:
        p(f"decompile failed: {e}")

funcs = [
    0x585eb0, 0x5a1540, 0x56dc80, 0x47eac0,
    0x523590, 0x4e8b50, 0x6b5e90, 0x5218b0, 0x698c10,
    0x420210, 0x533a60, 0x49c6b0, 0x5eb560, 0x5eb570,
    0x522d80, 0x473680, 0x454410, 0x62de20, 0x4a7350,
    0xa44ab0, 0x987c30, 0x98bcd0, 0x486050, 0x4ea8c0, 0x701590,
    0x5c08b0, 0x6197b0
]
for ea in funcs:
    dump_func(ea)

p("\n=== XREFS TO DW TASK CALLBACKS / STRUCTS 0xc8a7a0, 0xc8a7c0, 0xc8a7e0 ===")
for ea in (0xc8a7a0, 0xc8a7c0, 0xc8a7e0):
    p(f"Struct {ea:#x}:")
    for i in range(8):
        val = ida_bytes.get_dword(ea + 4 * i)
        nm = ida_name.get_name(val)
        p(f"  +{4*i:#x}: {val:#x} ({nm})")
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        p(f"  xref <- {x.frm:#x} in {f.start_ea:#x}" if f else f"  xref <- {x.frm:#x} (data)")

out.close()
idapro.close_database(False)
print("DONE script3")
