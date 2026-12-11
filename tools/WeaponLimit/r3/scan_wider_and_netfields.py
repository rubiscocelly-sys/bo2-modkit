#!/usr/bin/env python3
"""Scan wider range 0x03249000..0x0324B000, inspect 0x0074BB94 & 0x00B512FC,
and dump all ammo/clip/weapon netfield entries in games\\t6mp.exe."""

import json
import os
import struct
import subprocess
import sys

_TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths

EXE = r"games\t6mp.exe"
KUNA = paths.KUNA


class PE:
    def __init__(self, path):
        with open(path, "rb") as f:
            self.data = f.read()
        e_lfanew = struct.unpack_from("<I", self.data, 0x3C)[0]
        num_sec = struct.unpack_from("<H", self.data, e_lfanew + 6)[0]
        opt_sz = struct.unpack_from("<H", self.data, e_lfanew + 20)[0]
        opt_off = e_lfanew + 24
        self.image_base = struct.unpack_from("<I", self.data, opt_off + 28)[0]
        sec_off = opt_off + opt_sz
        self.sections = []
        for i in range(num_sec):
            o = sec_off + i * 40
            name = self.data[o : o + 8].split(b"\x00", 1)[0].decode("ascii", "replace")
            vsz, va, rsize, roff = struct.unpack_from("<IIII", self.data, o + 8)
            self.sections.append((name, self.image_base + va, vsz, roff, rsize))

    def off_to_va(self, off):
        for name, sva, vsz, roff, rsize in self.sections:
            if roff <= off < roff + rsize:
                return sva + (off - roff), name
        return None, None

    def va_to_off(self, va):
        for name, sva, vsz, roff, rsize in self.sections:
            span = max(vsz, rsize)
            if sva <= va < sva + span:
                off = roff + (va - sva)
                if off < roff + rsize:
                    return off
                return None
        return None

    def read_u32(self, va):
        off = self.va_to_off(va)
        if off is None:
            return None
        return struct.unpack_from("<I", self.data, off)[0]

    def read_i32(self, va):
        off = self.va_to_off(va)
        if off is None:
            return None
        return struct.unpack_from("<i", self.data, off)[0]

    def read_cstr(self, va, maxlen=128):
        if not va or va < self.image_base:
            return None
        off = self.va_to_off(va)
        if off is None:
            return None
        end = self.data.find(b"\x00", off, off + maxlen)
        if end == -1:
            end = off + maxlen
        raw = self.data[off:end]
        if raw and all(0x20 <= b < 0x7F for b in raw):
            return raw.decode("ascii")
        return None


def main():
    pe = PE(EXE)
    mv = memoryview(pe.data)

    # 1. Wider scan 0x03249000..0x0324B000
    print("=== Raw u32 hits in [0x03249000..0x0324B000] outside [0x0324A140..0x0324AE50] ===")
    for off in range(0, len(pe.data) - 3):
        val = struct.unpack_from("<I", mv, off)[0]
        if 0x03249000 <= val <= 0x0324B000 and not (0x0324A140 <= val <= 0x0324AE50):
            va, sec = pe.off_to_va(off)
            print(f"  sec={sec:8s} off=0x{off:06X} va=0x{va:08X} val=0x{val:08X}")

    # 2. Scan ALL netfield tables in .rdata (around 0x00C70000..0x00D80000) for ammo/clip/cap/weap/emblem/card
    print("\n=== Netfield scan in .rdata (0x00C70000..0x00D80000) for ammo/clip/cap/emblem/card ===")
    # A netfield entry is 20 bytes: [cstr_ptr, offset (<0x10000), size (1,2,4,8,etc), bits (-100..64), flags (0..16)]
    seen = set()
    for va in range(0x00C70000, 0x00D80000, 4):
        p = pe.read_u32(va)
        s = pe.read_cstr(p)
        if not s:
            continue
        low = s.lower()
        if any(k in low for k in ("ammo", "clip", "cap", "emblem", "card", "clan", "tag", "option")):
            off_val = pe.read_u32(va + 4)
            sz = pe.read_u32(va + 8)
            bits = pe.read_i32(va + 12)
            f16 = pe.read_u32(va + 16)
            if off_val is not None and off_val < 0x10000 and sz in (1, 2, 4, 8, 12, 16) and -128 <= bits <= 64:
                # Find table start
                cur = va
                while pe.read_cstr(pe.read_u32(cur - 0x14)):
                    cur -= 0x14
                key = (cur, s, off_val, sz, bits)
                if key not in seen:
                    seen.add(key)
                    print(f"  table=0x{cur:08X} entry=0x{va:08X}: {s:40s} off=0x{off_val:04X} sz={sz} bits={bits:4d} f16=0x{f16:X}")


if __name__ == "__main__":
    main()
