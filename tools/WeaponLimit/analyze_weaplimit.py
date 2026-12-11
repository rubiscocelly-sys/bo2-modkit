#!/usr/bin/env python3
"""Read-only static analyzer for t6mp.exe weapon limits and Plutonium pool patches.

Uses Python standard library only (runs under `python -I`).
Reproduces Question 1, Question 2 (weapon-indexed tables & overflow chain), and
Question 5 (Plutonium bootstrapper pool[25]/pool[30]/pool[48] checks).
"""

import os
import struct
import sys


class PEImage:
    """Minimal read-only PE32 parser using struct."""

    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            self.data = f.read()
        e_lfanew = struct.unpack_from("<I", self.data, 0x3C)[0]
        if self.data[e_lfanew : e_lfanew + 4] != b"PE\x00\x00":
            raise ValueError(f"Not a PE file: {path}")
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

    def read_bytes(self, va, n):
        off = self.va2off(va)
        if off is None:
            return b""
        return self.data[off : off + n]

    def read_cstr(self, va, maxlen=128):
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


def index_u32_in_section(pe, sec_name):
    _, sva, _, roff, rsize = pe.get_section(sec_name)
    mv = memoryview(pe.data)[roff : roff + rsize]
    refs = {}
    for i in range(0, len(mv) - 3):
        v = struct.unpack_from("<I", mv, i)[0]
        refs.setdefault(v, []).append(sva + i)
    return refs, roff, roff + rsize, sva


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


def analyze_t6mp(pe):
    u32_text, t_off, _, _ = index_u32_in_section(pe, ".text")

    print("=== [Q1] Weapon Index Registration, Counter & 256 Guards (t6mp.exe) ===")
    checks_q1 = [
        ("BG_SetupWeaponIndex [inferred]", 0x00955D60,
         "mov eax,[0x324D990]; inc eax; movzx esi,al; mov [0x324D990],eax; [ebx*4+0x324CD88]=def"),
        ("BG_FindWeaponIndexForName [inferred]", 0x00699500,
         "calls 0x00635030 (hash lookup) -> if missing calls BG_SetupWeaponIndex(0x00955D60)"),
        ("BG_GetNumWeapons [inferred]", 0x004707B0,
         "returns *(int*)0x0324D990 + 1"),
        ("BG_GetWeaponVariantDef [inferred]", 0x005C35B0,
         "and eax,0xff; return *(0x0324CD88 + eax*4) (silent mod-256 wrap, no guard)"),
        ("BG_GetWeaponDef [inferred]", 0x005225F0,
         "and eax,0xff; ecx=*(0x0324CD88 + eax*4); return *(ecx+8)"),
        ("SaveRegisteredWeapons [string:0x00C16AA8]", 0x005B7F30,
         "0x005B7F7B: cmp edx, 0x100 -> error 'SaveRegisteredWeapons: Too many weapon configstrings'"),
    ]
    for label, va, desc in checks_q1:
        b = pe.read_bytes(va, 16).hex()
        print(f"  0x{va:08X} {label:42s} | bytes={b} | {desc}")

    # Verify exact bytes at critical Q1 instructions
    assert pe.read_bytes(0x00955D65, 17) == bytes.fromhex(
        "A190D92403400FB6F08BDE81E3FF000000"
    ), "Unexpected bytes in BG_SetupWeaponIndex"
    assert pe.read_bytes(0x005B7F7B, 6) == bytes.fromhex("81FA00010000"), (
        "Unexpected bytes at SaveRegisteredWeapons cmp edx, 0x100"
    )
    print(f"  Counter 0x0324D990 refs: {len(u32_text.get(0x0324D990, []))} "
          f"(reset to 0 at 0x00542E8D)")

    print("\n=== [Q2] Weapon-Indexed & Adjacent Arrays in .data (t6mp.exe) ===")
    # (addr, name, name_evidence, elem_size, capacity, index_domain, note)
    tables = [
        (0x0324A158, "bg_weaponSubTable_A158", "inferred", 4, 256,
         "counter 0x0324AD58 (no 256 check)", "Written by 0x00624D20; read by 0x004CD3F0/0x005C2470"),
        (0x0324A558, "bg_weaponSubTable_A558", "inferred", 4, 256,
         "counter 0x0324A154 (no 256 check)", "Written by 0x00488820/0x005E8D20"),
        (0x0324A958, "bg_weaponSubTable_A958", "inferred", 4, 256,
         "counter 0x0324A150 (no 256 check)", "Written by 0x00486710/0x00525260 -> OVERFLOWS INTO 0x0324AD58+"),
        (0x0324CD88, "bg_weaponVariantDefs", "inferred", 4, 256,
         "weaponIndex & 0xFF", "Primary WeaponVariantDef* table; wraps mod 256 at 0x00955D87"),
        (0x0324D188, "bg_weaponHashTable", "inferred", 8, 256,
         "weaponIndex & 0xFF (qsort/bsearch)", "{djb2_lower_hash, weaponIndex}; filled by 0x004686B0"),
        (0x021EA230, "g_weaponRegisteredFlags", "inferred", 4, 256,
         "weaponIndex (zeroed 0x400B in 0x006976E0)", "Set to 1 in G_RegisterWeapon(0x00526860) & 0x00839DF0"),
        (0x0113F208, "cg_weaponSoundHandles", "inferred", 4, 256,
         "weaponIndex & 0xFF", "Populated from WeaponDef+0x3AC in CG_RegisterWeapon(0x0054E4FA)"),
        (0x010A7E28, "cg_weaponsArrayPtrs", "inferred", 4, 1,
         "localClientNum (ptr -> 256*0x24 = 0x2400B)", "Allocated in 0x005AD31F (0x2400B); zeroed in 0x005D2F17"),
        (0x0323ED90, "bg_itemInfoTable", "inferred", 0x8C, 256,
         "itemIndex < 0x100 (statstable)", "Cleared 0xAB74B in 0x00406D50; checked <0x100 in 0x00635B3C"),
        (0x029862A0, "cl_itemBitmask_29862A0", "inferred", 8, 1,
         "NOT weaponIndex (localClient/controller)", "Subfields 0x029862A8/B0.. referenced directly inside block"),
    ]

    sorted_vars = sorted(v for v in u32_text if 0x00D42000 <= v <= 0x043A7C04)
    for addr, name, ev, esz, cap, dom, note in tables:
        end = addr + esz * cap
        refs = u32_text.get(addr, [])
        funcs = sorted(set(find_func_start(pe, r, t_off) for r in refs))
        nxt = [v for v in sorted_vars if end <= v < end + 0x100][:4]
        nxt_str = ", ".join(f"0x{x:08X}" for x in nxt)
        print(f"  0x{addr:08X}..0x{end:08X} | {name:24s} ({ev:8s}) | "
              f"esz=0x{esz:X} cap={cap:3d} | refs={len(refs):2d} funcs={len(funcs):2d} | next=[{nxt_str}]")
        print(f"      idx={dom}; {note}")

    print("\n=== [Q2 Detail] Overflow Target Layout After 0x0324A958[256] ===")
    layout = [
        (0x0324AD58, 4, "cnt_A158 [inferred]", "Counter for 0x0324A158 (overwritten at A958[256])"),
        (0x0324AD60, 24, "g_weaponOptionGroupCounts[6] [string groups at 0x0104B978]",
         "6 DWORD counts (camo, tag, emblem, reticle, lens, reticle_color); overwritten at A958[258..263]"),
        (0x0324AD78, 0x78, "g_attachmentHashes[30] [inferred]", "30 attachment name hashes"),
        (0x0324ADF0, 0x960, "g_weaponOptionGroupTable[6][100] [inferred]", "6x100 option index map (A958[294..])"),
        (0x0324BDE0, 0xFA0, "g_weaponOptions[100] [inferred, stride 0x28]",
         "+0x14 (0x0324BDF4) = image/material ptr returned by 0x00514C60 (GetWeaponOptionImage)"),
    ]
    for va, sz, nm, desc in layout:
        delta = (va - 0x0324A958) // 4
        print(f"  0x{va:08X} (+0x{sz:03X}B, A958[{delta:4d}]): {nm} -- {desc}")

    grp_names = [pe.read_cstr(pe.read_u32(0x0104B978 + i * 4)) for i in range(6)]
    print(f"  String evidence @ 0x0104B978[0..5]: {grp_names}")


def analyze_plutonium(pe_t6, pe_boot):
    print("\n=== [Q5] Plutonium Bootstrapper Pool & Weapon Checks ===")
    for idx in (25, 30, 48):
        nm = pe_t6.read_cstr(pe_t6.read_u32(0x00D4A8F0 + idx * 4))
        sz = pe_t6.read_u32(0x00D4AFD0 + idx * 4)
        pt = pe_t6.read_u32(0x00D4B390 + idx * 4)
        print(f"  t6mp.exe vanilla pool[{idx:2d}] ({nm:16s}): size={sz:4d} (0x{sz:X}), ptr=0x{pt:08X}")

    # Check plutonium-bootstrapper-win32.exe .main for pool resize func 0x13997250
    # Verify exact bytes of pool[25] resize at 0x139972F0..0x13997331
    # 6A 19 (push 0x19) ... C1 E0 09 (shl eax, 9 => 512) ... C7 40 64 00 02 00 00 (mov [eax+0x64], 0x200)
    snippet = pe_boot.read_bytes(0x139972F0, 0x41)
    assert b"\x6a\x19" in snippet and b"\xc1\xe0\x09" in snippet and b"\xc7\x40\x64\x00\x02\x00\x00" in snippet, (
        "Unexpected bytes at Plutonium pool[25] resize"
    )
    print("  Plutonium 0x139972F0..0x13997331: CONFIRMED pool[25] (weapon, off=0x64) resized 256 -> 512 (0x200)")

    _, mva, _, moff, msize = pe_boot.get_section(".main")
    mbytes = pe_boot.data[moff : moff + msize]
    targets = [
        ("pool[48].size (0x00D4B090)", 0x00D4B090),
        ("pool[48].ptr  (0x00D4B450)", 0x00D4B450),
        ("pool[48].base (0x016D41F8)", 0x016D41F8),
        ("pool[30].size (0x00D4B048)", 0x00D4B048),
        ("pool[30].ptr  (0x00D4B408)", 0x00D4B408),
        ("pool[30].base (0x015779E8)", 0x015779E8),
        ("SaveRegisteredWeapons 0x100 (0x005B7F7B)", 0x005B7F7B),
        ("bg_lastParsedWeaponIndex (0x0324D990)", 0x0324D990),
        ("bg_weaponVariantDefs (0x0324CD88)", 0x0324CD88),
    ]
    for label, val in targets:
        pat = struct.pack("<I", val)
        pos = 0
        hits = []
        while True:
            idx = mbytes.find(pat, pos)
            if idx == -1:
                break
            hits.append(f"0x{mva + idx:08X}")
            pos = idx + 1
        print(f"  Plutonium .main refs to {label:40s}: {hits if hits else 'NONE'}")


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    t6mp_path = os.path.join(root, "games", "t6mp.exe")
    boot_path = os.path.join(root, "bin4047", "plutonium-bootstrapper-win32.exe")

    pe_t6 = PEImage(t6mp_path)
    pe_boot = PEImage(boot_path)

    analyze_t6mp(pe_t6)
    analyze_plutonium(pe_t6, pe_boot)


if __name__ == "__main__":
    main()
