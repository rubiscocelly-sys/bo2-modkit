#!/usr/bin/env python3
"""Read-only analyzer for t6mp.exe Weapon bitfield masks, netfield tables, and configstring ranges."""

import struct
import sys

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
        if off is None:
            return None
        return struct.unpack_from("<I", self.data, off)[0]

    def read_i32(self, va):
        off = self.va2off(va)
        if off is None:
            return None
        return struct.unpack_from("<i", self.data, off)[0]

    def read_cstr(self, va, maxlen=128):
        if va < self.image_base:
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
    mv_t = memoryview(pe.data)[t_off : t_off + t_rsize]
    u32_text = {}
    for i in range(0, len(mv_t) - 3):
        v = struct.unpack_from("<I", mv_t, i)[0]
        u32_text.setdefault(v, []).append(t_va + i)

    print("=== [1] Weapon Bitfield Mask References in .text ===")
    masks = [
        0xFC0000FF, 0x03FFFFFF, 0xFC000000, 0xFFFFFF00, 0xFFFFFF01,
        0x04000000, 0x08000000, 0x10000000, 0x20000000, 0x40000000, 0x80000000,
        0x03FFFF00, 0xFBFFFFFF, 0xF7FFFFFF, 0xEFFFFFFF, 0xDFFFFFFF, 0xBFFFFFFF, 0x7FFFFFFF,
        0xC0000000, 0x3FFFFFFF, 0x0FFFFFFF, 0xF0000000,
    ]
    for m in masks:
        refs = u32_text.get(m, [])
        if m in (0xFC0000FF, 0x03FFFFFF, 0xFC000000, 0xFFFFFF00, 0xFFFFFF01) or len(refs) <= 40:
            funcs = sorted(set(find_func_start(pe, r, t_off) for r in refs))
            print(f"  0x{m:08X}: {len(refs):4d} refs, funcs({len(funcs)}): {[hex(f) for f in funcs[:15]]}")
        else:
            print(f"  0x{m:08X}: {len(refs):4d} refs")

    # Search for shr/shl by 0x1A (26) / 0x1B (27) / 0x1C (28) / 0x1D (29) / 0x1E (30) / 0x1F (31) near weapon funcs or 0xFC0000FF
    print("\n=== [2] Netfield Tables (stride 0x14) ===")
    samples = [0x00D557A4, 0x00D56400, 0x00D58664, 0x00D5A0E0, 0x00D5DB18]
    seen_starts = set()
    for sva in samples:
        cur = sva
        while pe.read_cstr(pe.read_u32(cur - 0x14) or 0):
            cur -= 0x14
        start = cur
        if start in seen_starts:
            continue
        seen_starts.add(start)
        entries = []
        while True:
            p_name = pe.read_u32(cur)
            nm = pe.read_cstr(p_name or 0)
            if not nm:
                break
            off_val = pe.read_u32(cur + 4)
            sz = pe.read_u32(cur + 8)
            bits = pe.read_i32(cur + 12)
            f16 = pe.read_u32(cur + 16)
            entries.append((nm, off_val, sz, bits, f16))
            cur += 0x14
        end = cur
        refs = u32_text.get(start, [])
        ref_funcs = sorted(set(find_func_start(pe, r, t_off) for r in refs))
        print(f"\nTable start=0x{start:08X} end=0x{end:08X} count={len(entries)} (sample=0x{sva:08X})")
        print(f"  .text refs to start: {[hex(r) for r in refs]} (funcs: {[hex(f) for f in ref_funcs]})")
        # Also print first 3 and any weapon-related entries
        print("  First 3 entries:")
        for i, e in enumerate(entries[:3]):
            print(f"    [{i:3d}] {e[0]:42s} off=0x{e[1]:04X} sz={e[2]} bits={e[3]:4d} f16=0x{e[4]:X}")
        print("  Weapon/camo/offhand/attach/perk/grenade/melee/ammo/dual/stowed/options entries:")
        for i, (nm, ov, sz, bits, f16) in enumerate(entries):
            low = nm.lower()
            if any(k in low for k in ("weap", "camo", "option", "offhand", "attach", "grenade", "melee", "ammo", "clip", "dual", "stowed", "held", "last")):
                print(f"    [{i:3d}] {nm:42s} off=0x{ov:04X} sz={sz} bits={bits:4d} (u=0x{bits&0xFFFFFFFF:X}) f16=0x{f16:X}")

    # Also check if there are any other netfield tables in 0x00D54000..0x00D60000 containing "weapon"
    print("\n=== [3] Scan 0x00D54000..0x00D61000 for other netfield-like structs with 'weapon' ===")
    for va in range(0x00D54000, 0x00D61000, 4):
        p = pe.read_u32(va)
        if p and 0x00B80000 <= p <= 0x00D40000:
            s = pe.read_cstr(p)
            if s and "weapon" in s.lower():
                # check if it's inside one of the 5 tables
                cur = va
                while pe.read_cstr(pe.read_u32(cur - 0x14) or 0):
                    cur -= 0x14
                if cur not in seen_starts:
                    print(f"  EXTRA @ 0x{va:08X} (table start 0x{cur:08X}): {s} off=0x{pe.read_u32(va+4):X} sz={pe.read_u32(va+8)} bits={pe.read_i32(va+12)}")

    # [4] Check configstring values around 0x800..0xB50 in .text
    print("\n=== [4] Configstring boundary constants around 0x800..0xB50 ===")
    for val in [0x80A, 0x82A, 0x82B, 0x92A, 0xA29, 0xA2A, 0xA31, 0xA32, 0xA41, 0xAF2, 0xAF3]:
        refs = u32_text.get(val, [])
        funcs = sorted(set(find_func_start(pe, r, t_off) for r in refs))
        print(f"  0x{val:04X} ({val:4d}): {len(refs):2d} refs -> funcs {[hex(f) for f in funcs[:8]]}")


if __name__ == "__main__":
    main()
