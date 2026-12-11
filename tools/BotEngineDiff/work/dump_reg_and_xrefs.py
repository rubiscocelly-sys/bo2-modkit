import os
import re
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes
import ida_funcs
import ida_name
import idautils
import idc
import ida_hexrays

ida_hexrays.init_hexrays_plugin()

out_dir = os.path.dirname(__file__)

# 1. Decompile sub_6943D0
cfunc = ida_hexrays.decompile(0x6943D0)
dec_text = str(cfunc)
with open(os.path.join(out_dir, "sub_6943D0.c"), "w", encoding="utf-8") as f:
    f.write(dec_text)
print("Decompiled sub_6943D0, lines:", len(dec_text.splitlines()))

# Also dump disasm of sub_6943D0
fn = ida_funcs.get_func(0x6943D0)
with open(os.path.join(out_dir, "sub_6943D0.asm"), "w", encoding="utf-8") as f:
    for ea in idautils.FuncItems(fn.start_ea):
        f.write(f"{ea:08X}: {idc.GetDisasm(ea)}\n")

# 2. List all bot_ strings and bot-related GSC builtin strings
with open(os.path.join(out_dir, "bot_strings.txt"), "w", encoding="utf-8") as f:
    for s in idautils.Strings():
        val = str(s)
        if "bot" in val.lower():
            f.write(f"{s.ea:08X}: {val}\n")

# 3. Callers of sub_6943D0
print("Callers of sub_6943D0:")
for x in idautils.XrefsTo(0x6943D0):
    cfn = ida_funcs.get_func(x.frm)
    print(f"  {x.frm:08X} in {ida_name.get_name(cfn.start_ea) if cfn else 'NOFUNC'} ({cfn.start_ea if cfn else 0:08X})")

idapro.close_database(False)
