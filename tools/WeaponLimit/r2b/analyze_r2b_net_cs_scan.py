#!/usr/bin/env python3
"""Inspect netfield pointer tables, configstring references, and Weapon bit-26..31 masks."""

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


def main():
    pe = PEImage(EXE)
    _, t_va, _, t_off, t_rsize = pe.get_section(".text")
    mv_t = memoryview(pe.data)[t_off : t_off + t_rsize]
    u32_text = {}
    for i in range(0, len(mv_t) - 3):
        v = struct.unpack_from("<I", mv_t, i)[0]
        u32_text.setdefault(v, []).append(t_va + i)

    # Search all sections for pointers to netfield tables
    net_tables = [
        0x00D54A58, 0x00D55010, 0x00D555D8, 0x00D55C58,
        0x00D57930, 0x00D57E80, 0x00D59B18, 0x00D5B728,
        0x00D5BCB8, 0x00D5C2C0, 0x00D5C350, 0x00D5C8E0,
        0x00D5CE48, 0x00D5D8E8, 0x00D5DF00, 0x00D5E478,
    ]
    print("=== [1] Cross-references to all netfield tables across sections ===")
    for sname, sva, _, roff, rsize in pe.sections:
        if rsize < 4:
            continue
        mv = memoryview(pe.data)[roff : roff + rsize]
        for i in range(0, len(mv) - 3, 4 if sname != ".text" else 1):
            v = struct.unpack_from("<I", mv, i)[0]
            if v in net_tables:
                print(f"  0x{v:08X} referenced in {sname} @ 0x{sva + i:08X}")

    # Also check what is at 0x00C8195C..0x00C819B0 and around 0x00D5EA30..0x00D5FF00
    print("\n=== [2] Check 0x00C81950..0x00C819A0 (netfield counts in 0x407e00) ===")
    for va in range(0x00C81950, 0x00C819B0, 4):
        print(f"  0x{va:08X}: {pe.read_u32(va)} (0x{pe.read_u32(va):X})")

    # Check all netfield tables starting from 0x00D54A00..0x00D60000 by walking every 0x14
    print("\n=== [3] Enumerate all contiguous netfield tables in 0x00D54000..0x00D60000 ===")
    va = 0x00D54000
    while va < 0x00D60000:
        nm = pe.read_cstr(pe.read_u32(va) or 0)
        if nm:
            start = va
            cnt = 0
            weap_fields = []
            while True:
                p = pe.read_u32(va)
                s = pe.read_cstr(p or 0)
                if not s:
                    break
                ov = pe.read_u32(va + 4)
                sz = pe.read_u32(va + 8)
                bits = pe.read_i32(va + 12)
                f16 = pe.read_u32(va + 16)
                low = s.lower()
                if any(k in low for k in ("weap", "camo", "offhand", "stowed", "melee", "renderoptions")):
                    weap_fields.append((cnt, s, ov, sz, bits, f16))
                cnt += 1
                va += 0x14
            if cnt >= 5:
                print(f"  Table 0x{start:08X}..0x{va:08X}: {cnt:3d} entries, first='{nm}', weap_hits={len(weap_fields)}")
                for idx, s, ov, sz, bits, f16 in weap_fields:
                    print(f"    [{idx:3d}] {s:38s} off=0x{ov:04X} sz={sz} bits={bits:3d} f16={f16}")
        else:
            va += 4

    # [4] Check where BG_SetupWeaponIndex / BG_GetWeaponVariantDef / 0x324CD88 / 0x323ED90 overlap
    print("\n=== [4] Calls to BG_GetWeaponIndexForName (0x4C0080) & BG_FindWeaponIndexForName (0x699500) near 0x323ED90 ===")
    # Check callers of 0x4C0080
    calls_4c0080 = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] == 0xE8:
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == 0x004C0080:
                calls_4c0080.append(t_va + i)
    print(f"  Total calls to 0x4C0080 (BG_GetWeaponIndexForName): {len(calls_4c0080)}")
    refs_323ed90 = set(u32_text.get(0x0323ED90, []))
    # Also check refs to 0x0323ED90 + offset (0x0323ED90..0x0323EE1C)
    refs_item = []
    for off_b in range(0, 0x8C):
        for r in u32_text.get(0x0323ED90 + off_b, []):
            refs_item.append((r, off_b))
    print(f"  Refs to 0x0323ED90+0..0x8B: {len(refs_item)}")


if __name__ == "__main__":
    main()
