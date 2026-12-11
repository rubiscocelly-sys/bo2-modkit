#!/usr/bin/env python3
"""Cross-check the 27 disp32 VAs written in poolexpand.cpp against games\\t6mp.exe."""

import re
import struct

CPP = r"_modtools\PoolExpand\release\src\poolexpand.cpp"
EXE = r"games\t6mp.exe"

cpp = open(CPP, encoding="ascii").read()
exe = open(EXE, "rb").read()

e_lfanew = struct.unpack_from("<I", exe, 0x3C)[0]
num_sec = struct.unpack_from("<H", exe, e_lfanew + 6)[0]
opt_sz = struct.unpack_from("<H", exe, e_lfanew + 20)[0]
opt_off = e_lfanew + 24
ib = struct.unpack_from("<I", exe, opt_off + 28)[0]
sec_off = opt_off + opt_sz
secs = []
for i in range(num_sec):
    o = sec_off + i * 40
    vsz, va, rsize, roff = struct.unpack_from("<IIII", exe, o + 8)
    secs.append((ib + va, max(vsz, rsize), roff, rsize))

def va2off(va):
    for sva, span, roff, rsize in secs:
        if sva <= va < sva + span:
            off = roff + (va - sva)
            if off < roff + rsize:
                return off
    return None

groups = [
    ("SHCAP_TABLE_REFS", 0x0324A158, 9),
    ("AMMO_TABLE_REFS",  0x0324A558, 8),
    ("CLIP_TABLE_REFS",  0x0324A958, 10),
]

total = 0
for name, expected_base, expected_cnt in groups:
    m = re.search(rf"static const uint32_t {name}\[\] = \{{(.*?)\}};", cpp, re.S)
    assert m, f"Missing array {name}"
    vas = [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]+)u", m.group(1))]
    assert len(vas) == expected_cnt, f"{name}: got {len(vas)}, expected {expected_cnt}"
    for va in vas:
        off = va2off(va)
        assert off is not None, f"Unmapped VA {va:#x}"
        val = struct.unpack_from("<I", exe, off)[0]
        assert val == expected_base, f"{name} @ {va:#x} (off {off:#x}): got {val:#x}, expected {expected_base:#x}"
    print(f"{name}: {len(vas)} VAs all verified == 0x{expected_base:08X}")
    total += len(vas)
print(f"Total verified in poolexpand.cpp: {total}")
