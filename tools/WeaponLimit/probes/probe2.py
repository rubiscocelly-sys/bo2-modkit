import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va):
    return pe.get_offset_from_rva(va - ib)

def off2va(off):
    return ib + pe.get_rva_from_offset(off)

text_sec = [s for s in pe.sections if s.Name.startswith(b".text")][0]
t_off, t_end = text_sec.PointerToRawData, text_sec.PointerToRawData + text_sec.SizeOfRawData
t_va = ib + text_sec.VirtualAddress

# Index all u32 values across .text, .rdata, .data
u32_text = {}
mv_t = memoryview(data)[t_off:t_end]
for i in range(0, len(mv_t) - 3):
    v = struct.unpack_from("<I", mv_t, i)[0]
    u32_text.setdefault(v, []).append(t_va + i)

u32_data = {}
for sname in (b".rdata", b".data"):
    sec = [s for s in pe.sections if s.Name.startswith(sname)][0]
    so, se = sec.PointerToRawData, sec.PointerToRawData + sec.SizeOfRawData
    sva = ib + sec.VirtualAddress
    mv = memoryview(data)[so:se]
    for i in range(0, len(mv) - 3, 4):
        v = struct.unpack_from("<I", mv, i)[0]
        u32_data.setdefault(v, []).append(sva + i)

def check_str(pat):
    pos = 0
    while True:
        idx = data.find(pat, pos)
        if idx == -1:
            break
        # look back up to 64 bytes for NUL
        nul = data.rfind(b"\x00", max(0, idx - 128), idx)
        s_start = nul + 1 if nul != -1 else idx
        s_end = data.find(b"\x00", idx, idx + 200)
        if s_end == -1: s_end = idx + 120
        try:
            va = off2va(s_start)
            va_exact = off2va(idx)
            s = data[s_start:s_end]
            t_refs = u32_text.get(va, []) + (u32_text.get(va_exact, []) if va_exact != va else [])
            d_refs = u32_data.get(va, []) + (u32_data.get(va_exact, []) if va_exact != va else [])
            print(f"  str@0x{va:08X} (match@0x{va_exact:08X}) text_refs={[hex(x) for x in t_refs]} data_refs={[hex(x) for x in d_refs]} | {s!r}")
        except Exception as e:
            pass
        pos = idx + len(pat)

print("=== Detailed string check ===")
for p in [b"BG_LoadWeaponVariantDef", b"attachmentUnique", b"attachmentunique",
          b"GetWeaponOptionImage", b"Too many different hintstring", b"CG_RegisterWeapon",
          b"SaveRegisteredWeapons", b"defaultweapon_mp", b"weaponOptions", b"weapon_mp",
          b"GetWeaponName", b"BG_GetWeaponDef", b"G_GetWeaponIndex", b"BG_FindWeapon"]:
    print(f"[{p.decode()}]")
    check_str(p)

# Find function starts for interesting .text refs
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

def find_func_start(va):
    off = va2off(va)
    cur = off
    while cur > t_off + 2:
        if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
            return off2va(cur)
        cur -= 1
    return va - 0x100

print("\n=== Pool table inspection around 0xD4AFD0 and 0xD4B390 ===")
# Check refs to 0xD4AFD0 and 0xD4B390
for addr, name in [(0xD4AFD0, "DB_XAssetPoolSizes"), (0xD4B390, "DB_XAssetPoolPtrs")]:
    refs = u32_text.get(addr, [])
    print(f"  {name} (0x{addr:08X}): {len(refs)} refs -> {[hex(x) for x in refs[:20]]}")

# Print pools 20..55 sorted by pool ptr to see memory layout around pool[25] and pool[48]
pools = []
for i in range(60):
    sz = struct.unpack_from("<I", data, va2off(0xD4AFD0 + i*4))[0]
    pt = struct.unpack_from("<I", data, va2off(0xD4B390 + i*4))[0]
    pools.append((i, sz, pt))
print("\n=== Pools sorted by ptr ===")
for i, sz, pt in sorted(pools, key=lambda x: x[2]):
    if pt != 0:
        print(f"  pool[{i:2d}] ptr=0x{pt:08X} size={sz:6d} (0x{sz:X})")

# Also inspect functions containing defaultweapon_mp and SaveRegisteredWeapons
print("\n=== Disasm snippets around key xrefs ===")
for label, va in [
    ("SaveRegisteredWeapons", 0x005B7FE4),
    ("defaultweapon_mp_1", 0x004DB480),
    ("defaultweapon_mp_2", 0x005A8A63),
    ("defaultweapon_mp_3", 0x005CFE04),
    ("defaultweapon_mp_4", 0x0095024C),
]:
    fs = find_func_start(va)
    print(f"\n--- {label} xref=0x{va:08X}, func_start=0x{fs:08X} ---")
    off = va2off(fs)
    for idx, ins in enumerate(md.disasm(data[off:off+0x250], fs)):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
        if idx > 90:
            break
