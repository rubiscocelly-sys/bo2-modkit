#!/usr/bin/env python3
"""Dump full playerState_t netfield table (0x00D567E8) and check for ammo/clip fields or MSG_WriteDeltaPlayerstate."""

import struct

EXE = r"games\t6mp.exe"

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
        return struct.unpack_from("<I", self.data, off)[0] if off is not None else None

    def read_i32(self, va):
        off = self.va_to_off(va)
        return struct.unpack_from("<i", self.data, off)[0] if off is not None else None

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
    cur = 0x00D567E8
    idx = 0
    print("=== playerState_t netfields at 0x00D567E8 ===")
    while True:
        p = pe.read_u32(cur)
        nm = pe.read_cstr(p)
        if not nm:
            break
        off = pe.read_u32(cur + 4)
        sz = pe.read_u32(cur + 8)
        bits = pe.read_i32(cur + 12)
        f16 = pe.read_u32(cur + 16)
        print(f"  [{idx:3d}] off=0x{off:04X} sz={sz} bits={bits:4d} f16=0x{f16:X} | {nm}")
        idx += 1
        cur += 0x14

if __name__ == "__main__":
    main()
