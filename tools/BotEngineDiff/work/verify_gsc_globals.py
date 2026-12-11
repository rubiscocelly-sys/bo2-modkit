import os
import struct
import idapro

exe_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "games", "t6mp.exe"))
with open(exe_path, "rb") as f:
    data = f.read()

pe_off = struct.unpack_from("<I", data, 0x3C)[0]
num_sec = struct.unpack_from("<H", data, pe_off + 6)[0]
opt_sz = struct.unpack_from("<H", data, pe_off + 20)[0]
img_base = struct.unpack_from("<I", data, pe_off + 24 + 28)[0]
sec_off = pe_off + 24 + opt_sz
sections = []
for i in range(num_sec):
    s = sec_off + i * 40
    name = data[s:s+8].split(b"\x00")[0].decode("ascii", "replace")
    vsize, vaddr, rsize, rptr = struct.unpack_from("<IIII", data, s + 8)
    sections.append((name, vaddr, vsize, rptr, rsize))

def raw_to_va(off):
    for name, vaddr, vsize, rptr, rsize in sections:
        if rptr <= off < rptr + rsize:
            return img_base + vaddr + (off - rptr), name
    return None, None

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)
import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()

def get_cstr(va):
    if va < 0x00400000 or va > 0x02000000:
        return None
    s = ida_bytes.get_strlit_contents(va, -1, 0)
    return s.decode("ascii", "replace") if s else None

# Inspect where getdifficulty, getplayers, setyawspeed, allowbottargetting are in .rdata/.data
for raw in [0x96b0b0, 0x94b2f0, 0x96b2f4, 0x872d10, 0x8755c0, 0x94d1c8]:
    va, sec = raw_to_va(raw)
    print(f"raw=0x{raw:08X} -> va=0x{va:08X} ({sec}):")
    for off in range(-4, 24, 4):
        dw = ida_bytes.get_dword(va + off)
        s = get_cstr(dw)
        fn = ida_funcs.get_func(dw)
        extra = f"STR({s})" if s else (f"FN({ida_name.get_name(fn.start_ea)})" if fn and fn.start_ea == dw else "")
        print(f"  0x{va+off:08X}: 0x{dw:08X} {extra}")

# Scan the global GSC function table around va of 0x94b2f0 (getplayers)
va_gp, _ = raw_to_va(0x94b2f0)
ea = va_gp
while ea > 0x00C00000 and get_cstr(ida_bytes.get_dword(ea - 24)):
    ea -= 24
start = ea
glist = []
while True:
    s = get_cstr(ida_bytes.get_dword(ea))
    if not s:
        break
    fn = ida_bytes.get_dword(ea + 16)
    dev = ida_bytes.get_dword(ea + 20)
    glist.append((s, fn, dev))
    ea += 24
print(f"\nGSC Global Functions table: 0x{start:08X}..0x{ea:08X} ({len(glist)} entries)")
for s, fn, dev in glist:
    if any(k in s.lower() for k in ("bot", "diff", "yaw", "pitch", "fov", "react", "aim", "grenade", "sprint", "strafe", "perk")):
        print(f"  GSCFunc: {s:30s} fn=0x{fn:08X} dev={dev}")

# Also check script_mover / vehicle / actor method table at raw 0x872d10 (setyawspeed)
va_sy, _ = raw_to_va(0x872d10)
print(f"\n=== Check setyawspeed implementation at 0x{va_sy:08X} ===")
fn_sy = ida_bytes.get_dword(va_sy + 16)
print(f"  setyawspeed fn = 0x{fn_sy:08X}")
print(str(ida_hexrays.decompile(fn_sy)))

# Check what 0x00893D9A (sub_6D10A0) and 0x005CCB40 do in 0x00893A90
print("\n=== Check sub_6D10A0 (G_RunFrame?) ===")
print(str(ida_hexrays.decompile(0x006D10A0))[:1500])

idapro.close_database(False)
