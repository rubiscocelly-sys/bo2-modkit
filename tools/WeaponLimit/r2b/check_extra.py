#!/usr/bin/env python3
"""Check 0x00C7A2C8 / 0x00D5D3C0 / 0x00D5B198 netfields, 0xFFFFFF00 in weapon funcs, and GetBaseWeaponItemIndex refs."""

import struct

EXE = r"games\t6mp.exe"


class PEImage:
    def __init__(self, path):
        with open(path, "rb") as f:
            self.data = f.read()
        e_lfanew = struct.unpack_from("<I", self.data, 0x3C)[0]
        num_sec = struct.unpack_from("<H", self.data, e_lfanew + 6)[0]
        opt_size = struct.unpack_from("<H", self.data, e_lfanew + 20)[0]
        opt_off = e_lfanew + 24
        self.image_base = struct.unpack_from("<I", self.data, opt_off + 28)[0]
        sec_off = opt_off + opt_size
        self.sections = []
        for i in range(num_sec):
            o = sec_off + i * 40
            name = self.data[o : o + 8].split(b"\x00", 1)[0].decode("ascii", "replace")
            vsize, va, rsize, roff = struct.unpack_from("<IIII", self.data, o + 8)
            self.sections.append((name, self.image_base + va, vsize, roff, rsize))

    def get_section(self, name):
        for s in self.sections:
            if s[0] == name:
                return s
        return None

    def va2off(self, va):
        for _, sva, vsize, roff, rsize in self.sections:
            span = max(vsize, rsize)
            if sva <= va < sva + span:
                off = roff + (va - sva)
                if off < roff + rsize:
                    return off
                return None
        return None

    def off2va(self, off):
        for _, sva, _, roff, rsize in self.sections:
            if roff <= off < roff + rsize:
                return sva + (off - roff)
        return None

    def read_u32(self, va):
        off = self.va2off(va)
        return struct.unpack_from("<I", self.data, off)[0] if off is not None else None

    def read_i32(self, va):
        off = self.va2off(va)
        return struct.unpack_from("<i", self.data, off)[0] if off is not None else None

    def read_cstr(self, va, maxlen=128):
        if not va or va < self.image_base:
            return None
        off = self.va2off(va)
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
    pe = PEImage(EXE)
    _, t_va, _, t_off, t_rsize = pe.get_section(".text")
    t_end = t_off + t_rsize
    mv_t = memoryview(pe.data)[t_off:t_end]
    u32_text = {}
    for i in range(0, len(mv_t) - 3):
        v = struct.unpack_from("<I", mv_t, i)[0]
        u32_text.setdefault(v, []).append(t_va + i)

    print("=== [1] Check 0x00C79E7C.. and 0x00C7A2C8.. and 0x00D5B198 / 0x00D5D3C0 ===")
    for start, cnt in [(0x00C79E7C, 1), (0x00C7A2C8, 67), (0x00D5B198, 71), (0x00D5D3C0, 66)]:
        print(f"Table 0x{start:08X} (cnt={cnt}):")
        for i in range(cnt):
            va = start + i * 0x14
            nm = pe.read_cstr(pe.read_u32(va))
            if nm:
                ov = pe.read_u32(va + 4)
                sz = pe.read_u32(va + 8)
                bits = pe.read_i32(va + 12)
                low = nm.lower()
                if i < 2 or any(k in low for k in ("weap", "camo", "offhand", "stowed", "melee", "render", "held", "last")):
                    print(f"  [{i:2d}] {nm:40s} off=0x{ov:04X} sz={sz} bits={bits}")

    print("\n=== [2] Check netfield tables referenced in 0x00407E00 (lines around 0x40829B..0x408600) ===")
    # Check all u32 in 0x00407E00..0x00408650 that point to .rdata (0xC70000..0xD60000)
    o1, o2 = pe.va2off(0x00407E00), pe.va2off(0x00408650)
    for i in range(o1, o2 - 3):
        v = struct.unpack_from("<I", pe.data, i)[0]
        if 0x00C79000 <= v <= 0x00D60000:
            nm = pe.read_cstr(pe.read_u32(v))
            if nm:
                print(f"  @0x{pe.off2va(i):08X}: 0x{v:08X} ('{nm}')")

    print("\n=== [3] Check 0x0323ED90 (bg_itemInfo) refs & GetBaseWeaponItemIndex ===")
    idx = pe.data.find(b"GetBaseWeaponItemIndex")
    if idx != -1:
        va = pe.off2va(idx)
        print(f"  'GetBaseWeaponItemIndex' @ 0x{va:08X}, refs={[hex(x) for x in u32_text.get(va, [])]}")
    # Also check global 0xFFFFFF00 / 0xFFFFFF01 counts in weapon funcs vs .text
    print(f"  .text 0xFFFFFF00 count: {len(u32_text.get(0xFFFFFF00, []))}, 0xFFFFFF01 count: {len(u32_text.get(0xFFFFFF01, []))}")


if __name__ == "__main__":
    main()
