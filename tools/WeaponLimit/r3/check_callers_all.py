#!/usr/bin/env python3
"""Verify:
1) All functions in .text that read/write [reg+0x204], [reg+0x20c], [reg+0x154], [reg+0x158], [reg+0x3d8]
   specifically check if any WeaponVariantDef/AttachmentUnique/WeaponDef field is accessed outside known writers.
2) Check if 0x0324A150..0x0324AD58 appears in any string, dvar, or configstring or savegame.
3) Check callers of 0x00486710, 0x00525260, 0x005E8D20, 0x00488820, 0x00624D20, 0x006BF980.
"""

import struct

EXE = r"games\t6mp.exe"
with open(EXE, "rb") as f:
    data = f.read()

e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
num_sec = struct.unpack_from("<H", data, e_lfanew + 6)[0]
opt_sz = struct.unpack_from("<H", data, e_lfanew + 20)[0]
opt_off = e_lfanew + 24
ib = struct.unpack_from("<I", data, opt_off + 28)[0]
sec_off = opt_off + opt_sz
secs = []
for i in range(num_sec):
    o = sec_off + i * 40
    name = data[o : o + 8].split(b"\x00", 1)[0].decode("ascii", "replace")
    vsz, va, rsize, roff = struct.unpack_from("<IIII", data, o + 8)
    secs.append((name, ib + va, vsz, roff, rsize))

t_sec = [s for s in secs if s[0] == ".text"][0]
_, t_va, _, t_off, t_rsize = t_sec
t_bytes = data[t_off : t_off + t_rsize]

def find_cc_func(off):
    cur = off
    while cur > t_off + 2:
        if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
            return t_va + (cur - t_off)
        cur -= 1
    return t_va

targets = [0x00486710, 0x00525260, 0x005E8D20, 0x00488820, 0x00624D20, 0x006BF980, 0x006E0CA0, 0x00955520, 0x00625CE0]
callers = {t: [] for t in targets}
for i in range(0, len(t_bytes) - 5):
    if t_bytes[i] == 0xE8:
        rel = struct.unpack_from("<i", t_bytes, i + 1)[0]
        tgt = (t_va + i + 5 + rel) & 0xFFFFFFFF
        if tgt in callers:
            callers[tgt].append((t_va + i, find_cc_func(t_off + i)))

print("=== Direct CALLers of target functions ===")
for t, lst in callers.items():
    print(f"  0x{t:08X}: {[(hex(v), hex(f)) for v, f in lst]}")

# Also check if any function pointers to these functions exist in .rdata or .data or .text
print("\n=== Pointer references to target functions in entire binary ===")
mv = memoryview(data)
for t in targets:
    pk = struct.pack("<I", t)
    pos = 0
    hits = []
    while True:
        idx = data.find(pk, pos)
        if idx == -1: break
        hits.append(hex(idx))
        pos = idx + 1
    if hits:
        print(f"  0x{t:08X} raw ptr hits: {hits}")
