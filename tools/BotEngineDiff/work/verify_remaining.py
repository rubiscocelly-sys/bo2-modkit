import os
import struct
import idapro

exe_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "games", "t6mp.exe"))
with open(exe_path, "rb") as f:
    data = f.read()

# Raw scan for 0x00D4CCFC
pat = struct.pack("<I", 0x00D4CCFC)
pos = 0
print("Raw u32 hits for 0x00D4CCFC:")
while True:
    p = data.find(pat, pos)
    if p == -1: break
    print(f"  raw=0x{p:08X}")
    pos = p + 1

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)
import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()

# Find global GSC function table (e.g. via "getdifficulty" or "ishostforbots" or "setdvar" in 24-byte table?)
# Wait: earlier setdvar had a ref at 0x00C820F8 (8-byte table) and 0x00D6EC4C (scr_const).
# Let's check what functions reference 0x00C82060 or check 0x00C74000..0x00C83000 for "getdifficulty" / "getplayers"
for target_str in ["getdifficulty", "getplayers", "bullettrace", "setyawspeed", "allowbottargetting"]:
    for s in idautils.Strings():
        if str(s) == target_str:
            p2 = struct.pack("<I", s.ea)
            q = 0
            refs = []
            while True:
                p = data.find(p2, q)
                if p == -1: break
                refs.append(hex(p))
                q = p + 1
            print(f"String {target_str!r} (0x{s.ea:08X}) raw refs: {refs}")

# Check setyawspeed in method table (if any) and allowbottargetting
# Let's inspect 0x00C740B8..0x00C76000 for global GSC function table!
print("\n=== Check 0x00C740B0..0x00C74200 ===")
for ea in range(0x00C740B0, 0x00C74200, 4):
    dw = ida_bytes.get_dword(ea)
    sl = ida_bytes.get_strlit_contents(dw, -1, 0)
    if sl:
        print(f"  0x{ea:08X}: 0x{dw:08X} STR({sl.decode('ascii','replace')})")

# Check sub_893xxx function start and strings
print("\n=== Check 0x00893900..0x00893D00 ===")
for ea in range(0x00893A50, 0x00893B30):
    b = ida_bytes.get_byte(ea)
# Find function prologue before 0x00893D9F
ea = 0x00893900
while ea < 0x00893B50:
    dis = idc.GetDisasm(ea)
    if "push    ebp" in dis or "sub     esp" in dis or "SV_" in dis or "G_" in dis or "call" in dis:
        print(f"  0x{ea:08X}: {dis}")
    ea += idc.get_item_size(ea)

# Also check strings referenced in 0x00893800..0x00893F00
print("\nStrings in 0x00893800..0x00894100:")
ea = 0x00893800
while ea < 0x00894100:
    for x in idautils.XrefsFrom(ea):
        sl = ida_bytes.get_strlit_contents(x.to, -1, 0)
        if sl:
            print(f"  0x{ea:08X}: {sl.decode('ascii','replace')!r}")
    ea += idc.get_item_size(ea)

# Also check if sub_56EF00, sub_5CCB40, sub_81F4A0, sub_54D190, sub_669430 have exact prologues/bytes
print("\n=== Prologues and Read Site Exact Bytes ===")
sites = [
    ("sub_5CCB40", 0x005CCB40, 20),
    ("sub_56EF00", 0x0056EF00, 20),
    ("bot_Fov_read1", 0x0056EF19, 16),
    ("bot_Fov_read2", 0x0056EF48, 16),
    ("bot_MaxFireTime_read", 0x0056F141, 16),
    ("bot_MinFireTime_read", 0x0056F14C, 16),
    ("sub_54D190", 0x0054D190, 20),
    ("bot_AllowGrenades_read", 0x0054D1C8, 16),
    ("sub_669430", 0x00669430, 20),
    ("bot_SprintDistance_read", 0x00669757, 16),
    ("sub_81F4A0", 0x0081F4A0, 20),
    ("bot_YawSpeed_read", 0x0081F530, 16),
]
for label, ea, n in sites:
    bs = ida_bytes.get_bytes(ea, n)
    print(f"  {label:24s} @ 0x{ea:08X}: {bs.hex(' ')}")

idapro.close_database(False)
