import os
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()

# 1. Inspect 0x0088B460 and xrefs to "AllowAttack" / "ThrowGrenade" / "AllowAds"
print("=== Inspect 0x0088B460 ===")
for ea in range(0x0088B440, 0x0088B490):
    b = ida_bytes.get_byte(ea)
print("Bytes at 0x0088B440:", ida_bytes.get_bytes(0x0088B440, 64).hex(" "))

# Find GSC method table by looking at where PlayerCmd_* functions are referenced
# Check xrefs to sub_824050..sub_825AE0 via raw scan or IDA xrefs
# Actually let's check xrefs to strings like "throwgrenade", "allowattack", "allowads", "lookat"
print("\n=== GSC method/func name string xrefs ===")
for s in idautils.Strings():
    val = str(s)
    if val in ("throwgrenade", "allowattack", "allowads", "lookat", "clearlookat", "addgoal",
               "atgoal", "cancelgoal", "getgoal", "hasgoal", "findthreats", "melee",
               "pressattackbutton", "pressusebutton", "pressdtpbutton", "predictposition",
               "botleavegame", "botsighttracepassed", "botsetfailsafenode", "botsetdefaultclass",
               "botclassadditem", "botclassaddattachment", "botclasssetweaponoption",
               "allowbottargetting", "ishostforbots", "getdifficulty", "botsetdifficulty"):
        xs = [(hex(x.frm), ida_name.get_name(x.frm)) for x in idautils.XrefsTo(s.ea)]
        print(f"  {val:25s} (0x{s.ea:08X}) -> {xs}")

# Check what is at 0x00D6F000..0x00D70000 or where Scr_GetMethod/Scr_GetFunction looks
# Wait: 0x00D6FB80 had 'botsetfailsafenode'. Let's look around 0x00D6FB00..0x00D6FC40
print("\n=== Around 0x00D6FB00 (string pointer table?) ===")
for ea in range(0x00D6FAE0, 0x00D6FC60, 4):
    dw = ida_bytes.get_dword(ea)
    s = ida_bytes.get_strlit_contents(dw, -1, 0)
    if s:
        print(f"  0x{ea:08X}: 0x{dw:08X} -> {s.decode('ascii', 'replace')}")
    else:
        print(f"  0x{ea:08X}: 0x{dw:08X}")

# Check xrefs to 0x00D6FB04 or nearby base of that table
for base_cand in range(0x00D6D000, 0x00D70000, 4):
    xs = list(idautils.XrefsTo(base_cand))
    if xs:
        for x in xs:
            fn = ida_funcs.get_func(x.frm)
            print(f"Xref to 0x{base_cand:08X} from 0x{x.frm:08X} ({ida_name.get_name(fn.start_ea) if fn else 'NOFUNC'}) | {idc.GetDisasm(x.frm)}")

idapro.close_database(False)
