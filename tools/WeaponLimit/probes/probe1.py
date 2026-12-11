import struct, re, pefile, capstone

EXE = r"games\t6mp.exe"
BOOT = r"bin4047\plutonium-bootstrapper-win32.exe"

for p in [EXE, BOOT]:
    pe = pefile.PE(p, fast_load=True)
    ib = pe.OPTIONAL_HEADER.ImageBase
    print(f"=== {p} (ImageBase=0x{ib:08X}) ===")
    for s in pe.sections:
        name = s.Name.decode(errors="ignore").rstrip("\x00")
        print(f"  {name:10s} VA=0x{ib+s.VirtualAddress:08X}..0x{ib+s.VirtualAddress+s.Misc_VirtualSize:08X} "
              f"raw=0x{s.PointerToRawData:08X}..0x{s.PointerToRawData+s.SizeOfRawData:08X}")

pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va):
    return pe.get_offset_from_rva(va - ib)

def off2va(off):
    return ib + pe.get_rva_from_offset(off)

def read_u32(va):
    return struct.unpack_from("<I", data, va2off(va))[0]

def read_cstr(va, maxlen=128):
    if va < ib:
        return None
    try:
        off = va2off(va)
    except Exception:
        return None
    if off < 0 or off >= len(data):
        return None
    end = data.find(b"\x00", off, off + maxlen)
    if end == -1:
        end = off + maxlen
    return data[off:end].decode("ascii", errors="replace")

print("\n=== Pool entries around 25 and 48 ===")
# Check 0xD4AFD0 (sizes), 0xD4B390 (ptrs), maybe names table?
for idx in [25, 26, 47, 48, 49]:
    sz = read_u32(0xD4AFD0 + idx * 4)
    pt = read_u32(0xD4B390 + idx * 4)
    print(f"  pool[{idx:2d}]: size={sz} (0x{sz:X}), ptr=0x{pt:08X}")

# Search for pool name pointers or dump 0xD4AFD0..0xD4B500
print("\n=== Searching key strings in t6mp.exe ===")
patterns = [
    b"SaveRegisteredWeapons",
    b"BG_LoadWeaponVariantDef",
    b"attachmentUnique",
    b"attachmentunique",
    b"GetWeaponOptionImage",
    b"weaponOptions",
    b"Too many",
    b"BG_SetupWeapon",
    b"BG_Weapon",
    b"BG_GetWeapon",
    b"G_GetWeaponIndexForName",
    b"BG_FindWeaponIndexForName",
    b"BG_GetWeaponDef",
    b"BG_GetWeaponVariantDef",
    b"CG_RegisterWeapon",
    b"BG_RegisterWeapon",
    b"weapon_mp",
    b"defaultweapon",
]
text_sec = [s for s in pe.sections if s.Name.startswith(b".text")][0]
t_off = text_sec.PointerToRawData
t_end = t_off + text_sec.SizeOfRawData
t_va = ib + text_sec.VirtualAddress
mv_text = memoryview(data)[t_off:t_end]

# Build index of all u32 constants in .text
u32_locs = {}
for i in range(0, len(mv_text) - 3):
    v = struct.unpack_from("<I", mv_text, i)[0]
    u32_locs.setdefault(v, []).append(t_va + i)

for pat in patterns:
    pos = 0
    hits = []
    while True:
        idx = data.find(pat, pos)
        if idx == -1:
            break
        # walk back to start of cstring
        s_start = idx
        while s_start > 0 and 0x20 <= data[s_start - 1] < 0x7F:
            s_start -= 1
        s_end = data.find(b"\x00", idx, idx + 200)
        if s_end == -1:
            s_end = idx + 100
        try:
            va = off2va(s_start)
            s = data[s_start:s_end].decode("ascii", errors="replace")
            xrefs = u32_locs.get(va, [])
            if b"Too many" in pat:
                if any(k in s.lower() for k in ("weapon", "attach", "camo", "option", "config", "variant")):
                    hits.append((va, s, xrefs))
            else:
                hits.append((va, s, xrefs))
        except Exception:
            pass
        pos = idx + len(pat)
    if hits:
        print(f"\n[{pat.decode()}] ({len(hits)} strings):")
        seen_va = set()
        for va, s, xrefs in hits[:30]:
            if va in seen_va:
                continue
            seen_va.add(va)
            xstr = ", ".join(f"0x{x:08X}" for x in xrefs[:10])
            print(f"  0x{va:08X} (xrefs={len(xrefs)}: {xstr}): {s!r}")

# Also check references to 0xD4B034 (pool[25] size), 0xD4B090 (pool[48] size),
# 0xD4B390+25*4 = 0xD4B3F4 (pool[25] ptr), 0xD4B390+48*4 = 0xD4B450 (pool[48] ptr)
# and pool base addresses 0x014E1AD0 and 0x016D41F8
print("\n=== Direct .text refs to pool[25] & pool[48] metadata and bases ===")
targets = [
    (0xD4B034, "pool[25].size (weapon)"),
    (0xD4B3F4, "pool[25].ptr (weapon)"),
    (0x014E1AD0, "pool[25] base (weapon)"),
    (0xD4B090, "pool[48].size (attachmentunique)"),
    (0xD4B450, "pool[48].ptr (attachmentunique)"),
    (0x016D41F8, "pool[48] base (attachmentunique)"),
]
for addr, desc in targets:
    refs = u32_locs.get(addr, [])
    print(f"  {desc} (0x{addr:08X}): {len(refs)} refs -> {[hex(x) for x in refs]}")
