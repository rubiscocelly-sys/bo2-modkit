import os
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()
out_dir = os.path.dirname(__file__)

# 1. Inspect GSC Player Methods table around 0x00C73AD0..0x00C73FB0
# First check entry stride at 0x00C73E30 (throwgrenade) -> 0x00C73E40 (sub_824F60)
# Looks like 24 bytes or 16 bytes or 20 bytes per entry! Let's print dwords around 0x00C73E10..0x00C73E80
print("=== Sample GSC Method Table around 0x00C73E30 ===")
for ea in range(0x00C73E00, 0x00C73EC0, 4):
    dw = ida_bytes.get_dword(ea)
    s = ida_bytes.get_strlit_contents(dw, -1, 0)
    fn = ida_funcs.get_func(dw)
    extra = f"STR({s.decode('ascii','replace')})" if s else (f"FN({ida_name.get_name(fn.start_ea)})" if fn and fn.start_ea == dw else "")
    print(f"  0x{ea:08X}: 0x{dw:08X} {extra}")

# Dump all entries in that method table (step 20 or 24 or 16 - we'll see from sample, let's also write a full dump after checking)
# Also check GSC global function table via "getdvar" or "getdifficulty"
print("\n=== Sample GSC Global Function Table via getdvar / setdvar ===")
for s in idautils.Strings():
    if str(s) in ("getdvar", "setdvar", "getdvarint", "getdifficulty", "getplayers"):
        for x in idautils.XrefsTo(s.ea):
            print(f"  {str(s)} -> 0x{x.frm:08X}")
            for off in range(-8, 24, 4):
                ea = x.frm + off
                dw = ida_bytes.get_dword(ea)
                sl = ida_bytes.get_strlit_contents(dw, -1, 0)
                fn = ida_funcs.get_func(dw)
                extra = f"STR({sl.decode('ascii','replace')})" if sl else (f"FN({ida_name.get_name(fn.start_ea)})" if fn and fn.start_ea == dw else "")
                print(f"    0x{ea:08X}: 0x{dw:08X} {extra}")

# 2. Sample GSC client fields table around 0x00C71FE8 (sessionteam)
print("\n=== Sample GSC Field Table around 0x00C71FE8 ===")
for ea in range(0x00C71FC0, 0x00C72080, 4):
    dw = ida_bytes.get_dword(ea)
    s = ida_bytes.get_strlit_contents(dw, -1, 0)
    fn = ida_funcs.get_func(dw)
    extra = f"STR({s.decode('ascii','replace')})" if s else (f"FN({ida_name.get_name(fn.start_ea)})" if fn and fn.start_ea == dw else "")
    print(f"  0x{ea:08X}: 0x{dw:08X} {extra}")

# 3. Check 0x01065894 and 0x01065E08 in sub_701E00
print("\n=== Context for 0x01065894 and 0x01065E08 in sub_701E00 ===")
eas = list(idautils.FuncItems(0x00701E00))
for target in [0x01065894, 0x01065E08]:
    for x in idautils.XrefsTo(target):
        fn = ida_funcs.get_func(x.frm)
        if fn and fn.start_ea == 0x00701E00:
            idx = eas.index(x.frm)
            print(f"Target 0x{target:08X} around 0x{x.frm:08X}:")
            for i in range(max(0, idx-12), min(len(eas), idx+10)):
                print(f"  0x{eas[i]:08X}: {idc.GetDisasm(eas[i])}")

# 4. Check all xrefs to dword_2366BB4 (bot_t array)
print("\n=== Xrefs to dword_2366BB4 (bot_t[18] base) ===")
for x in idautils.XrefsTo(0x02366BB4):
    fn = ida_funcs.get_func(x.frm)
    print(f"  0x{x.frm:08X} in {ida_name.get_name(fn.start_ea) if fn else 'NOFUNC'} | {idc.GetDisasm(x.frm)}")

idapro.close_database(False)
