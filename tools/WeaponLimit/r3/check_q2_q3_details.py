#!/usr/bin/env python3
"""Check playerState_t netfields & non-netfield areas, MSG_WriteDeltaPlayerstate,
0x0104B978 group strings, and callers of 0x00693F20 / 0x00514C60 / 0x006108B0."""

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
    return data[o : o + 128].split(b"\x00", 1)[0].decode("latin1", "replace")

print("=== 0x0104B978 weaponOption groups ===")
for i in range(6):
    p = read_u32(0x0104B978 + i * 4)
    print(f"  [{i}] 0x{0x0324AD60 + i*4:08X} -> {read_cstr(p)!r}")

print("\n=== 0x0104B8E0 attachment slot names (30?) ===")
for i in range(30):
    p = read_u32(0x0104B8E0 + i * 4)
    print(f"  [{i:2d}] 0x{0x0324AD78 + i*4:08X} -> {read_cstr(p)!r}")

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

# Search for functions that reference 0x00D55C58, 0x00D57930, 0x00D5CE48, 0x00C80870
print("\n=== References to netfield tables / descriptors in .text ===")
for va in [0x00D55C58, 0x00D567E8, 0x00D57930, 0x00D5CE48, 0x00C80870]:
    pk = struct.pack("<I", va)
    pos = 0
    hits = []
    while True:
        idx = t_bytes.find(pk, pos)
        if idx == -1:
            break
        hits.append((t_va + idx, find_cc_func(t_off + idx)))
        pos = idx + 1
    print(f"  0x{va:08X}: {[(hex(v), hex(f)) for v, f in hits]}")

# Search for functions with both 0x3ec and 0x428 (playerState ammo/clip)
print("\n=== Functions referencing both 0x3EC and 0x428 ===")
p3ec = struct.pack("<I", 0x3EC)
p428 = struct.pack("<I", 0x428)
funcs_3ec = set()
pos = 0
while True:
    idx = t_bytes.find(p3ec, pos)
    if idx == -1: break
    funcs_3ec.add(find_cc_func(t_off + idx))
    pos = idx + 1
funcs_428 = set()
pos = 0
while True:
    idx = t_bytes.find(p428, pos)
    if idx == -1: break
    funcs_428.add(find_cc_func(t_off + idx))
    pos = idx + 1
both = sorted(funcs_3ec & funcs_428)
print(f"  {len(both)} funcs: {[hex(x) for x in both]}")

# Search for callers of Q3 functions
q3_funcs = [0x0042F1B0, 0x0045E0B0, 0x00508730, 0x00514C60, 0x005A8F40, 0x005D0900, 0x005FDB20, 0x00603AB0, 0x00647400, 0x00693F20, 0x006108B0]
callers = {q: [] for q in q3_funcs}
for i in range(0, len(t_bytes) - 5):
    if t_bytes[i] == 0xE8:
        rel = struct.unpack_from("<i", t_bytes, i + 1)[0]
        tgt = (t_va + i + 5 + rel) & 0xFFFFFFFF
        if tgt in callers:
            callers[tgt].append((t_va + i, find_cc_func(t_off + i)))
print("\n=== Callers of Q3 functions ===")
for q, lst in callers.items():
    print(f"  0x{q:08X}: {[(hex(v), hex(f)) for v, f in lst]}")
