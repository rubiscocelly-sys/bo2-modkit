import os
import struct
import idapro

exe_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "games", "t6mp.exe"))
with open(exe_path, "rb") as f:
    data = f.read()

# Parse PE sections manually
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

print("Scanning t6mp.exe raw bytes size:", len(data))
hits = []
for off in range(0, len(data) - 3):
    val = struct.unpack_from("<I", data, off)[0]
    if 0x021C4670 <= val <= 0x021C4720:
        hits.append((off, val))

print("Raw u32 hits in [0x021C4670, 0x021C4720]:", len(hits))

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)
import ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()

for off, val in hits:
    va, sec = raw_to_va(off)
    fn = ida_funcs.get_func(va) if va else None
    fn_name = ida_name.get_name(fn.start_ea) if fn else "NOFUNC"
    dis = idc.GetDisasm(va) if va else "N/A"
    print(f"  raw=0x{off:08X} ({sec}) va=0x{va if va else 0:08X} target=0x{val:08X} func={fn_name} | {dis}")

print("\nXrefs to unk_21C46E4 (0x021C46E4) and flt_D4CCFC (0x00D4CCFC):")
for target in [0x021C46E4, 0x00D4CCFC]:
    print(f"Target 0x{target:08X}:")
    for x in idautils.XrefsTo(target):
        fn = ida_funcs.get_func(x.frm)
        print(f"  0x{x.frm:08X} in {ida_name.get_name(fn.start_ea) if fn else 'NOFUNC'} | {idc.GetDisasm(x.frm)}")

print("\nDvars in sub_81F4A0:")
for target in [0x01065E30, 0x01065894, 0x01065DE8, 0x01065E08, 0x01065864, 0x01065854, 0x01065E3C, 0x01065E38, 0x01065DDC]:
    print(f"  0x{target:08X}:")
    for x in idautils.XrefsTo(target):
        fn = ida_funcs.get_func(x.frm)
        if fn and fn.start_ea != 0x0081F4A0:
            print(f"    0x{x.frm:08X} in {ida_name.get_name(fn.start_ea)} | {idc.GetDisasm(x.frm)}")

# Also check sub_44DFC0, sub_4645D0, sub_6226F0
for ea, nm in [(0x44DFC0, "sub_44DFC0"), (0x4645D0, "sub_4645D0"), (0x6226F0, "sub_6226F0")]:
    print(f"\n=== {nm} (0x{ea:08X}) ===")
    print(str(ida_hexrays.decompile(ea)))

idapro.close_database(False)
