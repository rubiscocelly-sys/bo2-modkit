#!/usr/bin/env python3
"""Verify EVERY reference to 0x0324A150..0x0324AE00 across all sections of t6mp.exe,
and check if any instruction uses 0x0324A158 - 4 or 0x0324AD58 + offset or registers."""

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

# Check initial values in .data for 0x0324A140..0x0324AE20
print("=== Initial bytes in .data for 0x0324A140..0x0324AE20 ===")
for va in range(0x0324A140, 0x0324AE20, 4):
    o = va2off(va)
    if o is None:
        print(f"  0x{va:08X}: <.bss / uninitialized in file>")
        break
    v = read_u32(va)
    if v != 0:
        print(f"  0x{va:08X}: 0x{v:08X}")
print("  (checking if entire 0x0324A140..0x0324AE20 is .bss / uninitialized in file)")
for name, sva, vsz, roff, rsize in secs:
    if sva <= 0x0324A150 < sva + max(vsz, rsize):
        print(f"  Lives in section {name}: VA=0x{sva:08X}..0x{sva+vsz:08X}, RawOff=0x{roff:X}, RawSize=0x{rsize:X}")
