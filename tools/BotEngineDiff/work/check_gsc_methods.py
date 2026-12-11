import os
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()

# 1. Check sub_50F460
print("=== sub_50F460 ===")
print(str(ida_hexrays.decompile(0x0050F460)))

# 2. Check sub_88B460 (GSC player method dispatcher?)
fn = ida_funcs.get_func(0x0088B460)
print("=== sub_88B460 or 0x0088B460 ===")
if fn:
    print(str(ida_hexrays.decompile(fn.start_ea)))
else:
    ea = 0x0088B400
    while ea < 0x0088B500:
        print(f"  {ea:08X}: {idc.GetDisasm(ea)}")
        ea += idc.get_item_size(ea)

# 3. Search all strings for 'bot' exact GSC methods or 'bot_' dvars (e.g. bot_AllowMovement)
print("\n=== bot_AllowMovement or other bot strings ===")
for s in idautils.Strings():
    val = str(s)
    if "allowmovement" in val.lower() or "botset" in val.lower() or "botget" in val.lower() or "difficulty" in val.lower():
        xs = [f"0x{x.frm:08X}" for x in idautils.XrefsTo(s.ea)]
        print(f"  0x{s.ea:08X}: {val!r} -> {xs}")

# 4. Check all functions in range 0x00824000..0x00825B00 (PlayerCmd_Bot* cluster)
print("\n=== Functions in 0x00824000..0x00825C00 ===")
for fea in idautils.Functions(0x00824000, 0x00825C00):
    print(f"  0x{fea:08X} {ida_name.get_name(fea)}")

idapro.close_database(False)
