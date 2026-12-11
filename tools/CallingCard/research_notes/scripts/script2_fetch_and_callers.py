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

p("=== 1. ALL 33 CALLERS OF sub_425E80 ===")
callers_425e80 = [
    0x402fd0, 0x408ef0, 0x42ffc0, 0x456b40, 0x488300, 0x4fed20, 0x5080d0, 0x522170,
    0x54c2a0, 0x570ee0, 0x574500, 0x5bf5c0, 0x5c2b50, 0x5c81e0, 0x5cc080, 0x5d8660,
    0x5e4290, 0x5e9c30, 0x5ea530, 0x642fe0, 0x651110, 0x69b9c0, 0x6c6fb0, 0x6cb730,
    0x6e4300, 0x6eff00, 0x6f1520, 0x7042d0, 0x8990d0, 0x91a9d0, 0x91aad0, 0x91ab90, 0x98bf60
]
for ea in callers_425e80:
    dump_func(ea, max_len=10000)

p("\n=== 2. POOL 0x2F382B0 DIRECT XREF & LOCK USERS & RELATED FUNCS ===")
related = [
    0x6b7c00, 0x576dd0, 0x55dff0, 0x62f940, 0x656e50,
    0x6e0000, 0x44b7e0, 0x91a8c0, 0x91a9a0, 0x4f35f0,
    0x601a60, 0x706500, 0x481090, 0x4b38f0
]
for ea in related:
    dump_func(ea, max_len=12000)

p("\n=== 3. RTTI / VTABLE XREFS FOR PublicProfileInfo & bdProfileInfo ===")
for target_str_ea in (0xd42128, 0xd42cd4):
    # type_info is at target_str_ea - 8
    ti_ea = target_str_ea - 8
    p(f"TypeDescriptor candidate {ti_ea:#x} (str {target_str_ea:#x}):")
    for x in idautils.XrefsTo(ti_ea):
        p(f"  xref <- {x.frm:#x}")
        # Check if this is CompleteObjectLocator+12 (i.e. COL starts at x.frm - 12)
        col_ea = x.frm - 12
        for x2 in idautils.XrefsTo(col_ea):
            p(f"    COL {col_ea:#x} <- {x2.frm:#x} (vtable-4? vtable={x2.frm+4:#x})")
            vt_ea = x2.frm + 4
            for x3 in idautils.XrefsTo(vt_ea):
                f = ida_funcs.get_func(x3.frm)
                p(f"      vtable {vt_ea:#x} <- {x3.frm:#x} in {f.start_ea:#x}" if f else f"      vtable {vt_ea:#x} <- {x3.frm:#x} (data)")
            # Also dump first 12 vtable slots
            for slot in range(12):
                fn = ida_bytes.get_dword(vt_ea + 4 * slot)
                if ida_funcs.get_func(fn):
                    p(f"      vtable[{slot}] = {fn:#x} ({ida_name.get_name(fn)})")

out.close()
idapro.close_database(False)
print("DONE script2")
