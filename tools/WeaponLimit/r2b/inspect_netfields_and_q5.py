#!/usr/bin/env python3
"""Inspect netfield eType table (0xC80878..), all 8-bit/26-bit netfields, and refine Q5 weapon index checks."""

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

    def va2off(self, va):
        for _, sva, vsize, roff, rsize in self.sections:
            span = max(vsize, rsize)
            if sva <= va < sva + span:
                off = roff + (va - sva)
                if off < roff + rsize:
                    return off
                return None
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

    # 1. Inspect 0x00C80870..0x00C80B90 (Netfield descriptor table!)
    print("=== [1] Netfield descriptor array around 0x00C80870 (stride 0x24 = 36 bytes?) ===")
    # Check stride between 0xC80878 and 0xC8089C = 0x24 (36 bytes)!
    for idx in range(25):
        base = 0x00C80870 + idx * 0x24
        vals = [pe.read_u32(base + k * 4) for k in range(9)]
        nm = pe.read_cstr(vals[0])
        print(f"  [{idx:2d}] @0x{base:08X}: name={str(nm):24s} f4=0x{vals[1]:08X} tbl=0x{vals[2]:08X} cnt={vals[3]:3d} f10={vals[4]} f14=0x{vals[5]:08X} f18={vals[6]} f1C={vals[7]} f20={vals[8]}")

    # 2. Check all unique (name, offset, size, bits) across ALL netfield tables in 0x00D54A58..0x00D5EA2C where bits in (4,7,8,20,26,27) or weapon/held/hand/item
    print("\n=== [2] All unique weapon/held/offhand/stowed/melee/camo/renderOptions/weaponModel netfield entries ===")
    seen = {}
    va = 0x00D54A58
    while va < 0x00D5EA30:
        nm = pe.read_cstr(pe.read_u32(va))
        if nm:
            ov = pe.read_u32(va + 4)
            sz = pe.read_u32(va + 8)
            bits = pe.read_i32(va + 12)
            f16 = pe.read_u32(va + 16)
            low = nm.lower()
            if any(k in low for k in ("weap", "camo", "offhand", "stowed", "melee", "renderoptions", "held", "laststand")):
                key = (nm, ov, sz, bits)
                seen.setdefault(key, []).append(va)
            va += 0x14
        else:
            va += 4
    for (nm, ov, sz, bits), addrs in sorted(seen.items()):
        print(f"  {nm:40s} off=0x{ov:04X} sz={sz} bits={bits:4d} (tables={len(addrs):2d}, first@0x{addrs[0]:08X})")

    # 3. Also check if `weapons[` or `heldWeapons` appears anywhere in .rdata strings!
    print("\n=== [3] Search .rdata for 'Weapon' / 'weapons' field-like strings ===")
    rdata_hits = []
    pos = 0
    while True:
        idx = pe.data.find(b"Weapon", pos)
        if idx == -1:
            break
        s = idx
        while s > 0 and pe.data[s - 1] != 0:
            s -= 1
        e = pe.data.find(b"\x00", idx, idx + 80)
        if e != -1:
            raw = pe.data[s:e]
            if all(0x20 <= b < 0x7F for b in raw) and len(raw) < 60:
                txt = raw.decode("ascii")
                if any(c in txt for c in (".", "[", "weap", "held", "last", "stowed", "offHand")):
                    rdata_hits.append(txt)
        pos = idx + 6
    for t in sorted(set(rdata_hits))[:60]:
        print(f"  {t}")


if __name__ == "__main__":
    main()
