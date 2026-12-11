import os
import idapro

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)

import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()

def get_cstr(va):
    if va < 0x00400000 or va > 0x02000000:
        return None
    s = ida_bytes.get_strlit_contents(va, -1, 0)
    if s:
        return s.decode("ascii", "replace")
    return None

# 1. Scan GSC Method Table (24-byte entries around 0x00C73E00)
ea = 0x00C73E30
while ea > 0x00C72000:
    if not get_cstr(ida_bytes.get_dword(ea - 24)):
        break
    ea -= 24
start_m = ea
methods = []
while True:
    s = get_cstr(ida_bytes.get_dword(ea))
    if not s:
        break
    fn = ida_bytes.get_dword(ea + 16)
    dev = ida_bytes.get_dword(ea + 20)
    methods.append((ea, s, fn, dev))
    ea += 24
print(f"GSC Player Methods table: 0x{start_m:08X}..0x{ea:08X} ({len(methods)} entries)")
for addr, s, fn, dev in methods:
    if any(k in s.lower() for k in ("bot", "diff", "yaw", "pitch", "fov", "react", "aim", "grenade", "sprint", "strafe", "perk", "look", "goal", "attack", "ads", "melee", "threat")):
        print(f"  Method: {s:30s} fn=0x{fn:08X} dev={dev}")

# 2. Scan GSC Global Function Table (around 0x00C820F8, stride 8? Wait let's check stride!)
print("\n=== Check GSC Global Function Table stride around 0x00C820F8 ===")
for x in range(0x00C820D0, 0x00C82130, 4):
    dw = ida_bytes.get_dword(x)
    s = get_cstr(dw)
    print(f"  0x{x:08X}: 0x{dw:08X} {s or ''}")

# Let's check what stride: 0x00C820F0 STR(changeState), +4 fn, +8 STR(setdvar), +12 fn! No, wait: 0x00C820F0..0x00C820F8 is 8 bytes! Wait what about dev flag?
# Let's scan backwards and forwards by 8 bytes from 0x00C820F8
ea = 0x00C820F8
while ea > 0x00C80000 and get_cstr(ida_bytes.get_dword(ea - 8)):
    ea -= 8
start_g = ea
gfuncs = []
while True:
    s = get_cstr(ida_bytes.get_dword(ea))
    if not s:
        break
    fn = ida_bytes.get_dword(ea + 4)
    gfuncs.append((ea, s, fn))
    ea += 8
print(f"GSC Global/Other Table at 0x{start_g:08X}..0x{ea:08X} ({len(gfuncs)} entries)")
for addr, s, fn in gfuncs:
    if any(k in s.lower() for k in ("bot", "diff", "yaw", "pitch", "fov", "react", "aim", "grenade", "sprint", "strafe", "perk")):
        print(f"  GTable: {s:30s} fn=0x{fn:08X}")

# Also search where "getdifficulty" or "setdvar" 24-byte/16-byte global builtin table is
for s in idautils.Strings():
    if str(s) == "getdifficulty":
        print("\nRefs to 'getdifficulty' string:")
        for x in idautils.XrefsTo(s.ea):
            print(f"  0x{x.frm:08X}")
    if str(s) == "getplayers":
        print("\nRefs to 'getplayers' string:")
        for x in idautils.XrefsTo(s.ea):
            print(f"  0x{x.frm:08X}")

# 3. Scan GSC Client Fields table (32-byte entries around 0x00C71FE8)
ea = 0x00C71FE8
while ea > 0x00C71000 and get_cstr(ida_bytes.get_dword(ea - 32)):
    ea -= 32
start_f = ea
fields = []
while True:
    s = get_cstr(ida_bytes.get_dword(ea))
    if not s:
        break
    off = ida_bytes.get_dword(ea + 8)
    typ = ida_bytes.get_dword(ea + 16)
    getter = ida_bytes.get_dword(ea + 28)
    setter = ida_bytes.get_dword(ea + 24)
    fields.append((ea, s, off, typ, setter, getter))
    ea += 32
print(f"\nGSC Client Fields table: 0x{start_f:08X}..0x{ea:08X} ({len(fields)} entries)")
for addr, s, off, typ, setter, getter in fields:
    print(f"  Field: {s:25s} off=0x{off:X} typ={typ} set=0x{setter:08X} get=0x{getter:08X}")

# 4. Check sub_4C2E50, sub_535B30, sub_4C0C50 (called in sub_669430)
for fea in [0x004C2E50, 0x00535B30, 0x004C0C50]:
    print(f"\n=== sub_{fea:08X} ===")
    print(str(ida_hexrays.decompile(fea)))

# 5. Check exact names of 0x01065894, 0x01065DE8, 0x01065864, 0x01065E08 in sub_701E00
print("\n=== Disasm of sub_701E00 around 0x00701F00..0x00702060 ===")
ea = 0x00701F20
while ea < 0x00702050:
    print(f"  {ea:08X}: {idc.GetDisasm(ea)}")
    ea += idc.get_item_size(ea)

idapro.close_database(False)
