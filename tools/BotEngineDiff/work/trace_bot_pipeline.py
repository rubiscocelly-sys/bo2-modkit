import os
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()
out_dir = os.path.dirname(__file__)
dec_dir = os.path.join(out_dir, "decompiled")

# 1. Inspect around 0x00893D9F
print("=== Disasm around 0x00893D9F ===")
ea = 0x00893D00
while ea < 0x00893E20:
    print(f"  {ea:08X}: {idc.GetDisasm(ea)}")
    ea += idc.get_item_size(ea)

# Check xrefs to 0x00893D00..0x00893DF0 or containing func
fn = ida_funcs.get_func(0x00893D9F)
print("Func containing 0x00893D9F:", hex(fn.start_ea) if fn else "None")
for start in range(0x00893B00, 0x00893DC0):
    xs = list(idautils.XrefsTo(start))
    if xs:
        for x in xs:
            cfn = ida_funcs.get_func(x.frm)
            print(f"  Xref to 0x{start:08X} from 0x{x.frm:08X} ({ida_name.get_name(cfn.start_ea) if cfn else 'NOFUNC'}) | {idc.GetDisasm(x.frm)}")

# 2. Decompile bot pipeline functions
more = [
    0x005243C0, 0x004775E0, 0x0055E7A0, 0x00573260,
    0x004DFCE0, 0x0048E480, 0x0081E300, 0x0081F0E0,
    0x0081F1D0, 0x0081FE20, 0x004033E0, 0x006BE780,
    0x00585AD0, 0x0053B720, 0x006E79B0
]
for fea in more:
    try:
        cfunc = ida_hexrays.decompile(fea)
        with open(os.path.join(dec_dir, f"sub_{fea:08X}.c"), "w", encoding="utf-8") as f:
            f.write(str(cfunc))
        print(f"Decompiled 0x{fea:08X}")
    except Exception as e:
        print(f"Decompile err 0x{fea:08X}: {e}")

# 3. Dump GSC builtin method/function table entries matching 'bot'
# Look at where strings like 'botsighttracepassed' (0x00C4B128) are referenced (0x00D6xxxx)
print("\n=== GSC Builtin table entries for bot* ===")
for s in idautils.Strings():
    val = str(s)
    if val.startswith("bot") or "bot" in val.lower():
        for x in idautils.XrefsTo(s.ea):
            if 0x00D00000 <= x.frm <= 0x00E00000:
                # In CoD GSC tables: name_ptr (4), func_ptr (4), dev_only (4) or similar
                # Check nearby dwords
                w0 = ida_bytes.get_dword(x.frm)
                w1 = ida_bytes.get_dword(x.frm + 4)
                w2 = ida_bytes.get_dword(x.frm + 8)
                print(f"  0x{x.frm:08X}: {val:30s} fn=0x{w1:08X} flag={w2}")

idapro.close_database(False)
