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

for target in [0x00824F60, 0x00824050, 0x00825040]:
    pat = struct.pack("<I", target)
    idx = 0
    while True:
        pos = data.find(pat, idx)
        if pos == -1:
            break
        va, sec = raw_to_va(pos)
        print(f"Found 0x{target:08X} at raw=0x{pos:08X} ({sec}) va=0x{va if va else 0:08X}")
        idx = pos + 1

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "t6mp.exe.i64"))
idapro.open_database(DB_PATH, True)
import ida_bytes, ida_funcs, ida_name, idautils, idc, ida_hexrays
ida_hexrays.init_hexrays_plugin()

# Find gclient/gentity field table via "sessionteam" or "maxhealth"
print("\n=== Searching for field tables ===")
for term in ["sessionteam", "maxhealth", "allowads", "throwgrenade", "botleavegame"]:
    for s in idautils.Strings():
        if str(s) == term:
            xs = [f"0x{x.frm:08X}({ida_name.get_name(x.frm)})" for x in idautils.XrefsTo(s.ea)]
            print(f"  {term} (0x{s.ea:08X}) xrefs: {xs}")
            # Also raw scan for s.ea
            pat = struct.pack("<I", s.ea)
            pos = 0
            raw_vas = []
            while True:
                p = data.find(pat, pos)
                if p == -1: break
                va, sec = raw_to_va(p)
                raw_vas.append(f"0x{va:08X}({sec})")
                pos = p + 1
            print(f"  {term} raw u32 refs: {raw_vas}")

# Also decompile all PlayerCmd_Bot* functions in 0x00824000..0x00825B00 to see what bot_t fields they touch
print("\n=== Bot GSC Methods summary ===")
for fea in sorted(idautils.Functions(0x00824000, 0x00825C00)):
    cfunc = ida_hexrays.decompile(fea)
    lines = str(cfunc).splitlines()
    # Extract any string literals in the function
    lits = []
    for item in idautils.FuncItems(fea):
        for xref in idautils.XrefsFrom(item):
            if xref.type in (1, 2, 3): # data refs
                sl = ida_bytes.get_strlit_contents(xref.to, -1, 0)
                if sl:
                    lits.append(sl.decode("ascii", "replace"))
    print(f"  0x{fea:08X} ({len(lines)} lines) strings={lits}")

idapro.close_database(False)
