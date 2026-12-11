#!/usr/bin/env python3
"""Check UIExpression table around 0x00D60E0C for Q3 functions, and check cspField_t tables for ammoIndex/clipIndex/sharedAmmoCap."""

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

def va2off(va):
    for name, sva, vsz, roff, rsize in secs:
        if sva <= va < sva + max(vsz, rsize):
            off = roff + (va - sva)
            if off < roff + rsize:
                return off
    return None

def read_u32(va):
    o = va2off(va)
    return struct.unpack_from("<I", data, o)[0] if o is not None else None

def read_cstr(va):
    if not va or va < ib:
        return None
    o = va2off(va)
    if o is None:
        return None
    raw = data[o : o + 128].split(b"\x00", 1)[0]
    if raw and all(0x20 <= b < 0x7F for b in raw):
        return raw.decode("ascii")
    return None

# 1. Search for pointers to UIExpression handler functions
handlers = [0x008BB890, 0x008BB9D0, 0x008BBA70, 0x008BBB20, 0x008BC070, 0x008BC110, 0x00974180, 0x00504260, 0x008220A0]
print("=== UIExpression / Script handler references ===")
for h in handlers:
    pk = struct.pack("<I", h)
    pos = 0
    while True:
        idx = data.find(pk, pos)
        if idx == -1: break
        for name, sva, vsz, roff, rsize in secs:
            if roff <= idx < roff + rsize:
                va = sva + (idx - roff)
                print(f"  handler 0x{h:08X} found at {name} 0x{va:08X}")
                break
        pos = idx + 1

# 2. Match 0x00D60AC0..0x00D61200 strings with 0x00D62140..0x00D62900 function pointers
print("\n=== UIExpression table mapping around 0x00D60E0C / 0x00D625B4 ===")
# Find index of 0x008BB9D0 (GetWeaponOptionImage, index 207 per REPORT.md)
base_fn_tbl = 0x00D625B4 - 207 * 4
base_str_tbl = 0x00D60E0C - 207 * 4
print(f"Estimated base_str_tbl=0x{base_str_tbl:08X}, base_fn_tbl=0x{base_fn_tbl:08X}")
for i in range(195, 240):
    sva = read_u32(base_str_tbl + i * 4)
    fva = read_u32(base_fn_tbl + i * 4)
    print(f"  [{i:3d}] str=0x{sva:08X} {read_cstr(sva)!r:32s} fn=0x{fva:08X}")

# 3. Check all cspField_t entries around 0x0104D400..0x0104E200 for ammo/clip/cap
print("\n=== Weapon cspField_t entries mentioning ammo/clip/cap ===")
for va in range(0x0104D400, 0x0104E200, 12):
    p = read_u32(va)
    s = read_cstr(p)
    if s and any(k in s.lower() for k in ("ammo", "clip", "cap", "share")):
        off = read_u32(va + 4)
        tp = read_u32(va + 8)
        wd = f" (WD+0x{off-0x2CC:X})" if off >= 0x2CC else ""
        print(f"  0x{va:08X}: {s!r:28s} off=0x{off:03X}{wd} type={tp}")
