#!/usr/bin/env python3
"""Question 5 scanner: count 8-bit weapon index patterns across .text and weapon-related functions."""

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
    lim = min(t_end - 2, off + 0x4000)
    while e < lim:
        if pe.data[e] == 0xCC and pe.data[e + 1] == 0xCC:
            break
        e += 1
    return pe.off2va(s), pe.off2va(e)


def count_patterns(buf):
    """Scan a byte buffer for exact x86-32 encodings of:
    - and eax, 0xff (25 FF 00 00 00)
    - and r/m32, 0xff (81 /4 FF 00 00 00: ModRM reg bits [5:3] == 4)
    - movzx r32, r/m8 (0F B6 <ModRM>)
    - cmp eax, 0x100 (3D 00 01 00 00)
    - cmp r/m32, 0x100 (81 /7 00 01 00 00: ModRM reg bits [5:3] == 7)
    """
    n = len(buf)
    c_and_ff = 0
    c_movzx_b = 0
    c_cmp_100 = 0
    for i in range(n - 5):
        b0 = buf[i]
        if b0 == 0x25 and buf[i + 1 : i + 5] == b"\xff\x00\x00\x00":
            c_and_ff += 1
        elif b0 == 0x81:
            modrm = buf[i + 1]
            reg = (modrm >> 3) & 7
            if reg == 4:
                # check if immediate FF 00 00 00 follows (at +2 for mod==3, or +2..+7 for mem)
                mod = (modrm >> 6) & 3
                rm = modrm & 7
                imm_off = i + 2
                if mod == 0 and rm == 5:
                    imm_off += 4
                elif mod == 0 and rm == 4:
                    sib = buf[i + 2]
                    imm_off += 1 + (4 if (sib & 7) == 5 else 0)
                elif mod == 1:
                    imm_off += 1 + (1 if rm == 4 else 0)
                elif mod == 2:
                    imm_off += 4 + (1 if rm == 4 else 0)
                if imm_off + 4 <= n and buf[imm_off : imm_off + 4] == b"\xff\x00\x00\x00":
                    c_and_ff += 1
            elif reg == 7:
                mod = (modrm >> 6) & 3
                rm = modrm & 7
                imm_off = i + 2
                if mod == 0 and rm == 5:
                    imm_off += 4
                elif mod == 0 and rm == 4:
                    sib = buf[i + 2]
                    imm_off += 1 + (4 if (sib & 7) == 5 else 0)
                elif mod == 1:
                    imm_off += 1 + (1 if rm == 4 else 0)
                elif mod == 2:
                    imm_off += 4 + (1 if rm == 4 else 0)
                if imm_off + 4 <= n and buf[imm_off : imm_off + 4] == b"\x00\x01\x00\x00":
                    c_cmp_100 += 1
        elif b0 == 0x3D and buf[i + 1 : i + 5] == b"\x00\x01\x00\x00":
            c_cmp_100 += 1
        elif b0 == 0x0F and buf[i + 1] == 0xB6:
            c_movzx_b += 1
    return c_and_ff, c_movzx_b, c_cmp_100


def main():
    pe = PEImage(EXE)
    _, t_va, t_vsize, t_off, t_rsize = pe.get_section(".text")
    t_end = t_off + t_rsize
    mv_t = memoryview(pe.data)[t_off:t_end]
    print(f".text VA=0x{t_va:08X} size=0x{t_rsize:X} ({t_rsize:,} bytes)")

    # 1. Global .text raw pattern counts
    g_and, g_movzx, g_cmp = count_patterns(mv_t)
    print(f"Global .text raw pattern hits:")
    print(f"  and reg/mem, 0xFF : {g_and}")
    print(f"  movzx r32, r/m8   : {g_movzx}")
    print(f"  cmp reg/mem, 0x100: {g_cmp}")

    # 2. Identify weapon-related functions
    weapon_apis = {
        0x005C35B0,  # BG_GetWeaponVariantDef
        0x005225F0,  # BG_GetWeaponDef
        0x009502B0,  # BG_GetWeaponName
        0x004C0080,  # BG_GetWeaponIndexForName
        0x00699500,  # BG_FindWeaponIndexForName
        0x004707B0,  # BG_GetNumWeapons
        0x00554D60,  # dual wield weapon helper
        0x00405F40,  # unpack attachments
        0x0068DDE0,  # unpack attachment uniques
        0x0056B9B0,  # check attachment
        0x004A6D50,  # pack weapon
        0x006D2B60,  # alt weapon
        0x0054E430,  # CG_RegisterWeapon
        0x00526860,  # G_RegisterWeapon
        0x00955D60,  # BG_SetupWeaponIndex
        0x005B7F30,  # SaveRegisteredWeapons
        0x005CFE00,  # CG_SetupWeaponConfigString
        0x004DA880,  # CG_ParseWeaponBitmask
        0x0043CF60,  # BG_FindWeaponIndexInHash
    }
    weapon_globals = {
        0x0324CD88, 0x0324D188, 0x0324D990, 0x0324D998,
        0x0324A158, 0x0324A558, 0x0324A958, 0x0324A150, 0x0324A154, 0x0324AD58,
        0x021EA230, 0x0113F208, 0x010A7E28,
        0x00D55010, 0x00D55C58, 0x00D57930, 0x00D5CE48,
    }

    weap_funcs = {}  # fs -> fe
    for a in weapon_apis:
        fs, fe = find_func_bounds(pe, a, t_off, t_end)
        if fs:
            weap_funcs[fs] = fe

    # Find all direct callers of weapon_apis
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            dst = (t_va + i + 5 + rel) & 0xFFFFFFFF
            if dst in weapon_apis:
                fs, fe = find_func_bounds(pe, t_va + i, t_off, t_end)
                if fs:
                    weap_funcs[fs] = fe

    # Also find all functions referencing weapon_globals
    for i in range(0, len(mv_t) - 3):
        v = struct.unpack_from("<I", mv_t, i)[0]
        if v in weapon_globals:
            fs, fe = find_func_bounds(pe, t_va + i, t_off, t_end)
            if fs:
                weap_funcs[fs] = fe

    print(f"\nWeapon-related functions identified (1-hop callers + global refs): {len(weap_funcs)}")

    w_and = w_movzx = w_cmp = 0
    funcs_with_and = []
    funcs_with_cmp = []
    funcs_with_movzx = []
    for fs, fe in sorted(weap_funcs.items()):
        if not fe or fe <= fs or fe - fs > 0x6000:
            continue
        o1, o2 = pe.va2off(fs), pe.va2off(fe)
        a, m, c = count_patterns(pe.data[o1:o2])
        w_and += a
        w_movzx += m
        w_cmp += c
        if a:
            funcs_with_and.append((fs, a))
        if c:
            funcs_with_cmp.append((fs, c))
        if m:
            funcs_with_movzx.append((fs, m))

    print(f"Inside {len(weap_funcs)} weapon-related functions:")
    print(f"  and reg/mem, 0xFF : {w_and:4d} hits across {len(funcs_with_and):3d} funcs")
    print(f"  movzx r32, r/m8   : {w_movzx:4d} hits across {len(funcs_with_movzx):3d} funcs")
    print(f"  cmp reg/mem, 0x100: {w_cmp:4d} hits across {len(funcs_with_cmp):3d} funcs")
    print(f"  Top functions with `and ..., 0xFF`: {[(hex(f), cnt) for f, cnt in sorted(funcs_with_and, key=lambda x: -x[1])[:15]]}")
    print(f"  All functions with `cmp ..., 0x100`: {[(hex(f), cnt) for f, cnt in sorted(funcs_with_cmp, key=lambda x: -x[1])]}")


if __name__ == "__main__":
    main()
