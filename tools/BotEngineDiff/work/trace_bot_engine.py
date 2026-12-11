import os
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()
out_dir = os.path.dirname(__file__)
dec_dir = os.path.join(out_dir, "decompiled")
os.makedirs(dec_dir, exist_ok=True)

def dump_callers(ea, depth=0, max_depth=4, visited=None):
    if visited is None:
        visited = set()
    fn = ida_funcs.get_func(ea)
    name = ida_name.get_name(fn.start_ea) if fn else f"0x{ea:08X}"
    indent = "  " * depth
    print(f"{indent}0x{ea:08X} ({name})")
    if depth >= max_depth or ea in visited:
        return
    visited.add(ea)
    for x in idautils.XrefsTo(ea):
        cfn = ida_funcs.get_func(x.frm)
        if cfn:
            print(f"{indent}  <- call from 0x{x.frm:08X} in 0x{cfn.start_ea:08X} ({ida_name.get_name(cfn.start_ea)}) | {idc.GetDisasm(x.frm)}")
            dump_callers(cfn.start_ea, depth + 1, max_depth, visited)
        else:
            print(f"{indent}  <- xref from 0x{x.frm:08X} (NOFUNC) | {idc.GetDisasm(x.frm)}")

print("=== CALL TREES ===")
for target in [0x0056EF00, 0x0054D190, 0x00669430, 0x0081F4A0]:
    print(f"\n--- Callers of 0x{target:08X} ---")
    dump_callers(target, 0, 5)

# Dump disassembly of the 4 reading functions
for ea in [0x0056EF00, 0x0054D190, 0x00669430, 0x0081F4A0]:
    fn = ida_funcs.get_func(ea)
    with open(os.path.join(dec_dir, f"sub_{ea:08X}.asm"), "w", encoding="utf-8") as f:
        for item in idautils.FuncItems(fn.start_ea):
            sz = idc.get_item_size(item)
            ib = ida_bytes.get_bytes(item, sz)
            f.write(f"{item:08X} [{ib.hex(' '):24s}]: {idc.GetDisasm(item)}\n")

# Decompile callers & key callees
extra_funcs = [
    0x0065B0E0, 0x0081E3F0, 0x005BCBD0, 0x0081ED60, 0x0081F0E0, 0x0081FE20,
    0x005EAEA0, 0x00418440, 0x006AE210, 0x007F5EE0
]
# Also add direct callers of the 4 functions
for target in [0x0056EF00, 0x0054D190, 0x00669430, 0x0081F4A0]:
    for x in idautils.XrefsTo(target):
        cfn = ida_funcs.get_func(x.frm)
        if cfn and cfn.start_ea not in extra_funcs:
            extra_funcs.append(cfn.start_ea)

for fea in extra_funcs:
    try:
        cfunc = ida_hexrays.decompile(fea)
        with open(os.path.join(dec_dir, f"sub_{fea:08X}.c"), "w", encoding="utf-8") as f:
            f.write(str(cfunc))
    except Exception as e:
        print(f"Decompile err 0x{fea:08X}: {e}")

# Check what sub_701E00 registers for the 0x01065xxx dvars in sub_81F4A0
print("\n=== Dvars in sub_701E00 referenced by sub_81F4A0 ===")
for target in [0x01065E30, 0x01065894, 0x01065DE8, 0x01065E08, 0x01065864, 0x01065854, 0x01065E3C, 0x01065E38, 0x01065DDC]:
    for x in idautils.XrefsTo(target):
        fn = ida_funcs.get_func(x.frm)
        if fn and fn.start_ea == 0x00701E00:
            # print 8 instructions before x.frm
            eas = list(idautils.FuncItems(fn.start_ea))
            idx = eas.index(x.frm)
            ctx = [idc.GetDisasm(eas[i]) for i in range(max(0, idx-8), min(len(eas), idx+2))]
            print(f"0x{target:08X} at 0x{x.frm:08X}:")
            for c in ctx:
                print("   ", c)

idapro.close_database(False)
