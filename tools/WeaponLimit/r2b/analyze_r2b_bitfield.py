#!/usr/bin/env python3
"""Find Weapon bitfield upper bits (26..31) in weapon functions, callers of 0x4c0080/0x699500, and CS segments."""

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


def find_func_bounds(pe, va, t_off, t_end):
    off = pe.va2off(va)
    if off is None:
        return None, None
    s = off
    while s > t_off + 2:
        if pe.data[s - 1] == 0xCC and pe.data[s - 2] == 0xCC:
            break
        s -= 1
    e = off
    lim = min(t_end - 2, off + 0x3000)
    while e < lim:
        if pe.data[e] == 0xCC and pe.data[e + 1] == 0xCC:
            break
        e += 1
    return pe.off2va(s), pe.off2va(e)


def main():
    pe = PEImage(EXE)
    _, t_va, _, t_off, t_rsize = pe.get_section(".text")
    t_end = t_off + t_rsize
    mv_t = memoryview(pe.data)[t_off:t_end]

    # 1. Collect all callers of core weapon APIs
    targets = {
        0x005C35B0: "BG_GetWeaponVariantDef",
        0x005225F0: "BG_GetWeaponDef",
        0x009502B0: "BG_GetWeaponName",
        0x004C0080: "BG_GetWeaponIndexForName",
        0x00699500: "BG_FindWeaponIndexForName",
        0x004707B0: "BG_GetNumWeapons",
        0x00554D60: "BG_GetDualWieldWeapon?",
    }
    callers = {k: [] for k in targets}
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            dst = (t_va + i + 5 + rel) & 0xFFFFFFFF
            if dst in callers:
                callers[dst].append(t_va + i)

    print("=== [1] Core weapon API caller counts ===")
    weap_funcs = set()
    for dst, name in targets.items():
        fs_list = []
        for c in callers[dst]:
            fs, fe = find_func_bounds(pe, c, t_off, t_end)
            fs_list.append(fs)
            if dst in (0x005C35B0, 0x005225F0, 0x009502B0, 0x00554D60):
                weap_funcs.add((fs, fe))
        print(f"  {name:30s} (0x{dst:08X}): {len(callers[dst]):4d} calls across {len(set(fs_list)):4d} funcs")

    print("\n  Callers of BG_GetWeaponIndexForName (0x4C0080):")
    for c in callers[0x004C0080]:
        fs, _ = find_func_bounds(pe, c, t_off, t_end)
        print(f"    call @ 0x{c:08X} in func 0x{fs:08X}")
    print("  Callers of BG_FindWeaponIndexForName (0x699500):")
    for c in callers[0x00699500]:
        fs, _ = find_func_bounds(pe, c, t_off, t_end)
        print(f"    call @ 0x{c:08X} in func 0x{fs:08X}")

    # 2. Search inside weap_funcs for bit-26..31 constants or shifts (0x1a..0x1f)!
    print(f"\n=== [2] Scanning {len(weap_funcs)} weapon funcs for upper bits (26..31) masks/shifts ===")
    # Immediate masks: 0x03FFFFFF, 0xFC000000, 0xFC0000FF, 0x04000000, 0x08000000, 0x10000000, 0x20000000, 0x40000000, 0x80000000, 0xFBFFFFFF, 0xF7FFFFFF, 0xEFFFFFFF, 0xDFFFFFFF, 0xBFFFFFFF, 0x7FFFFFFF
    bit_masks = [
        0x03FFFFFF, 0xFC000000, 0xFC0000FF, 0x03FFFF00,
        0x04000000, 0x08000000, 0x10000000, 0x20000000, 0x40000000, 0x80000000,
        0xFBFFFFFF, 0xF7FFFFFF, 0xEFFFFFFF, 0xDFFFFFFF, 0xBFFFFFFF, 0x7FFFFFFF,
    ]
    mask_bytes = {struct.pack("<I", m): m for m in bit_masks}
    # Also x86 shift by imm8: C1 /4 ib (shl), C1 /5 ib (shr), where ib in 0x1A..0x1F (26..31)
    hits_by_mask = {m: set() for m in bit_masks}
    shift_hits = []
    for fs, fe in sorted(weap_funcs):
        if fe <= fs or fe - fs > 0x4000:
            continue
        o1, o2 = pe.va2off(fs), pe.va2off(fe)
        chunk = pe.data[o1:o2]
        for pat, m in mask_bytes.items():
            if pat in chunk:
                hits_by_mask[m].add(fs)
        # check C1 E0..FF 1A..1F (shl/shr r32, 26..31) -> ModRM reg field 4 (E0..E7) or 5 (E8..EF)
        for j in range(len(chunk) - 2):
            if chunk[j] == 0xC1 and (0xE0 <= chunk[j + 1] <= 0xEF) and (0x1A <= chunk[j + 2] <= 0x1F):
                op = "shl" if chunk[j + 1] < 0xE8 else "shr"
                reg = chunk[j + 1] & 7
                shift_hits.append((fs, fs + j, op, reg, chunk[j + 2]))

    for m in bit_masks:
        if hits_by_mask[m]:
            print(f"  mask 0x{m:08X} in {len(hits_by_mask[m]):2d} weapon funcs: {[hex(x) for x in sorted(hits_by_mask[m])[:15]]}")

    print(f"  shl/shr by 26..31 in weapon funcs: {len(shift_hits)} hits")
    for fs, va, op, reg, sh in shift_hits[:30]:
        print(f"    func 0x{fs:08X} @ 0x{va:08X}: {op} r{reg}, {sh} (0x{sh:X})")


if __name__ == "__main__":
    main()
