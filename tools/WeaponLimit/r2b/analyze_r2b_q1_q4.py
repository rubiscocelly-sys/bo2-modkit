#!/usr/bin/env python3
"""Analyze Weapon bitfield upper-bit callers, 0x43CF60 callers, 0xA81 writer, and Q5 x86 pattern counts."""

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


def find_func_start(pe, va, t_off):
    off = pe.va2off(va)
    if off is None:
        return None
    cur = off
    while cur > t_off + 2:
        if pe.data[cur - 1] == 0xCC and pe.data[cur - 2] == 0xCC:
            return pe.off2va(cur)
        cur -= 1
    return va


def main():
    pe = PEImage(EXE)
    _, t_va, _, t_off, t_rsize = pe.get_section(".text")
    t_end = t_off + t_rsize
    mv_t = memoryview(pe.data)[t_off:t_end]
    u32_text = {}
    for i in range(0, len(mv_t) - 3):
        v = struct.unpack_from("<I", mv_t, i)[0]
        u32_text.setdefault(v, []).append(t_va + i)

    # 1. Callers of bitfield & weapon lookup helpers
    targets = [
        0x00405F40, 0x0068DDE0, 0x0056B9B0, 0x004A6D50, 0x006D2B60, 0x00448E90,
        0x0043CF60, 0x005B7F30, 0x005CFE00, 0x004DA880,
    ]
    call_map = {t: [] for t in targets}
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            dst = (t_va + i + 5 + rel) & 0xFFFFFFFF
            if dst in call_map:
                call_map[dst].append(t_va + i)

    print("=== [1] Callers of bitfield, 0x43CF60, and CS_WEAPONS helpers ===")
    for t in targets:
        cs = call_map[t]
        fs = sorted(set(find_func_start(pe, c, t_off) for c in cs))
        print(f"  0x{t:08X}: {len(cs):3d} calls across {len(fs):3d} funcs -> {[hex(x) for x in fs[:12]]}")

    # 2. Check refs to 0xA81 (configstring precached weapon bitmask)
    refs_a81 = u32_text.get(0xA81, [])
    print(f"\n=== [2] Refs to 0xA81 (2689): {len(refs_a81)} -> {[(hex(r), hex(find_func_start(pe, r, t_off))) for r in refs_a81]} ===")

    # 3. Check 0x03FFFFFF and 0xFC000000 and 0x03FFFF00 in .text with context
    print("\n=== [3] Context of 0x03FFFFFF / 0xFC000000 / 0x03FFFF00 refs ===")
    for val in (0x03FFFFFF, 0xFC000000, 0x03FFFF00):
        refs = u32_text.get(val, [])
        print(f"  0x{val:08X}: {len(refs)} refs")
        for r in refs[:25]:
            fs = find_func_start(pe, r, t_off)
            print(f"    @ 0x{r:08X} in func 0x{fs:08X}")

    # 4. Also search for `0x1A` (26) shift in .text near `0x3F` or `0xFF`?
    # Wait: let's search for `shr reg, 0x1a` / `shl reg, 0x1a` across ALL .text!
    # C1 E8..EF 1A (shr r32, 0x1A) and C1 E0..E7 1A (shl r32, 0x1A)
    print("\n=== [4] All `shl/shr r32, 0x1A` (26) in entire .text ===")
    for i in range(0, len(mv_t) - 2):
        if mv_t[i] == 0xC1 and (0xE0 <= mv_t[i + 1] <= 0xEF) and mv_t[i + 2] == 0x1A:
            va = t_va + i
            op = "shl" if mv_t[i + 1] < 0xE8 else "shr"
            fs = find_func_start(pe, va, t_off)
            # check if nearby has 0x3F or 0xFF or 0xE8 call to weapon func
            ctx = bytes(mv_t[max(0, i - 24) : min(len(mv_t), i + 24)])
            has_3f_or_ff = (b"\x3f" in ctx) or (b"\xff\x00\x00\x00" in ctx) or (b"\xff" in ctx)
            if has_3f_or_ff:
                print(f"  0x{va:08X} (func 0x{fs:08X}): {op} r{mv_t[i+1]&7}, 0x1A")


if __name__ == "__main__":
    main()
