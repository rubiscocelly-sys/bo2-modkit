import os
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()
out_dir = os.path.dirname(__file__)
dec_dir = os.path.join(out_dir, "decompiled")

# 1. Dump disasm of key turn/aim/frame functions
for ea in [0x005CCB40, 0x004775E0, 0x0081F7A0, 0x0081E3F0, 0x004D5D30, 0x0055E7A0]:
    fn = ida_funcs.get_func(ea)
    with open(os.path.join(dec_dir, f"sub_{ea:08X}.asm"), "w", encoding="utf-8") as f:
        for item in idautils.FuncItems(fn.start_ea):
            sz = idc.get_item_size(item)
            ib = ida_bytes.get_bytes(item, sz)
            f.write(f"{item:08X} [{ib.hex(' '):24s}]: {idc.GetDisasm(item)}\n")

# 2. Find all "is not a bot" strings and trace their functions + callers (GSC method table)
print("=== GSC Bot Methods (from 'is not a bot' strings) ===")
bot_method_funcs = set()
for s in idautils.Strings():
    val = str(s)
    if "not a bot" in val.lower() or "bot" in val.lower() and "illegal" in val.lower():
        for x in idautils.XrefsTo(s.ea):
            fn = ida_funcs.get_func(x.frm)
            fea = fn.start_ea if fn else 0
            bot_method_funcs.add(fea)
            # Find xrefs to this function (method table entry)
            refs = []
            for fx in idautils.XrefsTo(fea):
                refs.append(f"0x{fx.frm:08X}")
            print(f"  0x{fea:08X} ({ida_name.get_name(fea)}) refs={refs} | {val}")

# Inspect the table around xrefs to sub_824F60
print("\n=== Xrefs to sub_824F60 and surrounding table entries ===")
for x in idautils.XrefsTo(0x00824F60):
    print(f"Xref to sub_824F60 at 0x{x.frm:08X}:")
    base = x.frm - 12 * 10
    for off in range(-60, 80, 4):
        ea = x.frm + off
        dw = ida_bytes.get_dword(ea)
        print(f"  0x{ea:08X}: 0x{dw:08X} ({ida_name.get_name(dw)})")

# Also check if any other functions in 0x00D6F000..0x00D70000 or wherever method table is have 'bot' in name
print("\n=== Check sub_55E7A0 and sub_573260 and sub_5EAEA0 and sub_5BCBD0 ===")
for ea in [0x0055E7A0, 0x00573260, 0x005EAEA0, 0x005BCBD0]:
    print(f"--- sub_{ea:08X} ---")
    print(str(ida_hexrays.decompile(ea)))

idapro.close_database(False)
