#!/usr/bin/env python3
"""Pure-stdlib PE scanner for all u32 occurrences in [0x0324A140..0x0324AE50] in games\\t6mp.exe,
plus disassembly via Kuna CLI around every hit."""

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
RANGE_START = 0x0324A140
RANGE_END   = 0x0324AE50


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


def main():
    pe = PE(EXE)
    mv = memoryview(pe.data)
    hits = []
    for off in range(0, len(pe.data) - 3):
        val = struct.unpack_from("<I", mv, off)[0]
        if RANGE_START <= val <= RANGE_END:
            va, sec = pe.off_to_va(off)
            hits.append({"off": off, "va": va, "sec": sec, "val": val})

    print(f"Total raw u32 hits in [0x{RANGE_START:08X}..0x{RANGE_END:08X}]: {len(hits)}")
    for h in hits:
        print(f"  sec={h['sec']:8s} file_off=0x{h['off']:06X} va=0x{h['va']:08X} val=0x{h['val']:08X}")

    with open(r"_modtools\WeaponLimit\r3\raw_u32_hits.json", "w", encoding="utf-8") as f:
        json.dump(hits, f, indent=2)


if __name__ == "__main__":
    main()
