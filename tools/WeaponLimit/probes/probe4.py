import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va): return pe.get_offset_from_rva(va - ib)
def off2va(off): return ib + pe.get_rva_from_offset(off)
def read_u32(va): return struct.unpack_from("<I", data, va2off(va))[0]
def read_cstr(va, maxlen=128):
    if va < ib: return None
    try: off = va2off(va)
    except Exception: return None
    if off < 0 or off >= len(data): return None
    end = data.find(b"\x00", off, off + maxlen)
    if end == -1: end = off + maxlen
    raw = data[off:end]
    if all(0x20 <= b < 0x7F for b in raw) and len(raw) > 0:
        return raw.decode("ascii")
    return None

text_sec = [s for s in pe.sections if s.Name.startswith(b".text")][0]
t_off, t_end = text_sec.PointerToRawData, text_sec.PointerToRawData + text_sec.SizeOfRawData
t_va = ib + text_sec.VirtualAddress
mv_t = memoryview(data)[t_off:t_end]
u32_text = {}
for i in range(0, len(mv_t) - 3):
    v = struct.unpack_from("<I", mv_t, i)[0]
    u32_text.setdefault(v, []).append(t_va + i)

# 1. Inspect 0x00D4A8A0..0x00D4B700 to see actual g_assetNames vs pools
print("=== 0x00D4A8F0..0x00D4AA20 (strings) ===")
for i in range(60):
    va = 0x00D4A8F0 + i * 4
    val = read_u32(va)
    s = read_cstr(val)
    print(f"  [{i:2d}] 0x{va:08X} -> {s!r} (0x{val:08X})")

# 2. Find xrefs to 0x00D60E0C or nearby table start (Lua UIExpression table)
print("\n=== Searching Lua UIExpression table around 0x00D60E0C ===")
for delta in range(-0x100, 0x40, 4):
    va = 0x00D60E0C + delta
    refs = u32_text.get(va, [])
    if refs:
        print(f"  table_candidate 0x{va:08X} (delta={delta}): text_refs={[hex(x) for x in refs]}")

# Find strings like 'weaponOptions', 'camo', 'GetWeaponOption', 'attachmentunique', 'attachmentUnique'
print("\n=== Searching camo / weaponOption / attachment strings in .rdata ===")
for pat in [b"weaponOption", b"WeaponOption", b"camo", b"Camo", b"attachmentunique", b"attachmentUnique", b"weaponTable", b"weapontable", b"BG_", b"CG_RegisterWeapon", b"G_GetWeapon"]:
    pos = 0
    hits = []
    while True:
        idx = data.find(pat, pos)
        if idx == -1: break
        nul = data.rfind(b"\x00", max(0, idx - 80), idx)
        ss = nul + 1 if nul != -1 else idx
        se = data.find(b"\x00", idx, idx + 150)
        if se == -1: se = idx + 100
        try:
            va = off2va(ss)
            s = data[ss:se]
            refs = u32_text.get(va, [])
            if refs or b"Option" in pat or b"Camo" in pat or b"camo" in pat:
                hits.append((va, s, refs))
        except Exception:
            pass
        pos = idx + len(pat)
    if hits:
        print(f"\n[{pat.decode()}] ({len(hits)} hits):")
        seen = set()
        for va, s, refs in hits:
            if va in seen: continue
            seen.add(va)
            if len(seen) > 25: break
            print(f"  0x{va:08X} refs={[hex(x) for x in refs[:6]]} | {s[:90]!r}")

# 3. Check all .text calls to BG_GetWeaponVariantDef (0x005C35B0) and BG_GetNumWeapons (0x004707B0) and 0x00699500
print("\n=== Call counts to key weapon functions ===")
for fva, fname in [
    (0x005C35B0, "BG_GetWeaponVariantDef(idx)"),
    (0x004707B0, "BG_GetNumWeapons()"),
    (0x00699500, "BG_FindWeaponIndexForName?"),
    (0x004C0080, "BG_GetWeaponIndexForName?"),
    (0x00955D60, "BG_SetupWeaponIndex?"),
    (0x006F9030, "DB_FindXAssetHeader"),
]:
    # find E8 rel32 calls in .text
    calls = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] == 0xE8:
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            target = (t_va + i + 5 + rel) & 0xFFFFFFFF
            if target == fva:
                calls.append(t_va + i)
    print(f"  {fname:32s} @ 0x{fva:08X}: {len(calls)} direct calls -> {[hex(x) for x in calls[:12]]}")
