#!/usr/bin/env python3
"""Inspect 0x00B512C0, check playerState_t offsets 0x230..0x470 & 0x5E0..0xC00,
and search for functions referencing WeaponVariantDef+0x204/+0x20C, AU+0x154/+0x158, WeaponDef+0x3D8."""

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

# Search for +0x204, +0x20C, +0x154, +0x158, +0x3D8 as 32-bit displacements in .text
targets = {
    0x204: "WVD+0x204 (ammoIndex)",
    0x20C: "WVD+0x20C (clipIndex)",
    0x154: "AU+0x154 (ammoIndex)",
    0x158: "AU+0x158 (clipIndex)",
    0x3D8: "WD+0x3D8 (sharedAmmoCapIndex)",
}

# Also check calls to 0x00506630 (BG_AmmoForWeapon?) and 0x0061C2D0 (BG_ClipForWeapon?) and 0x004CD3F0 and 0x005C2470
calls_to = {
    0x00506630: [],
    0x0061C2D0: [],
    0x004CD3F0: [],
    0x005C2470: [],
    0x006E0CA0: [],
    0x006BF980: [],
}

for i in range(0, len(t_bytes) - 5):
    if t_bytes[i] == 0xE8:
        rel = struct.unpack_from("<i", t_bytes, i + 1)[0]
        target = (t_va + i + 5 + rel) & 0xFFFFFFFF
        if target in calls_to:
            calls_to[target].append((t_va + i, find_cc_func(t_off + i)))

for tgt, lst in calls_to.items():
    print(f"CALL 0x{tgt:08X}: {len(lst)} sites -> funcs={sorted(set(hex(fn) for _, fn in lst))[:30]}")

print("\n=== Searching 0x204, 0x20C, 0x154, 0x158, 0x3D8 near weapon calls or 0x005C35B0/0x005225F0/0x0068DDE0 ===")
# Find all callers of 0x005C35B0 (BG_GetWeaponVariantDef), 0x005225F0 (BG_GetWeaponDef), 0x0068DDE0 (unpack AU)
weapon_getters = {0x005C35B0, 0x005225F0, 0x0068DDE0, 0x00405F40}
w_funcs = set()
for i in range(0, len(t_bytes) - 5):
    if t_bytes[i] == 0xE8:
        rel = struct.unpack_from("<i", t_bytes, i + 1)[0]
        target = (t_va + i + 5 + rel) & 0xFFFFFFFF
        if target in weapon_getters:
            w_funcs.add(find_cc_func(t_off + i))
print(f"Total weapon-getter caller functions: {len(w_funcs)}")

for val, desc in targets.items():
    packed = struct.pack("<I", val)
    pos = 0
    hits_in_w = []
    while True:
        idx = t_bytes.find(packed, pos)
        if idx == -1:
            break
        fn = find_cc_func(t_off + idx)
        if fn in w_funcs or fn in (0x00486710, 0x00525260, 0x005E8D20, 0x00488820, 0x00624D20, 0x004CD3F0, 0x005C2470):
            hits_in_w.append((t_va + idx, fn))
        pos = idx + 1
    print(f"  {desc}: {len(hits_in_w)} hits in weapon funcs -> {[(hex(v), hex(f)) for v, f in hits_in_w[:40]]}")
