import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va): return pe.get_offset_from_rva(va - ib)
def off2va(off): return ib + pe.get_rva_from_offset(off)
def read_u32(va): return struct.unpack_from("<I", data, va2off(va))[0]
def read_i32(va): return struct.unpack_from("<i", data, va2off(va))[0]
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

# 1. Dump netfield tables around 0x00D557A4, 0x00D56400, 0x00D58664, 0x00D5A0E0, 0x00D5DB18
print("=== Inspecting Netfield entry stride around 0x00D56400 & 0x00D58664 & 0x00D5A0E0 ===")
for center in [0x00D56400, 0x00D58664, 0x00D5A0E0, 0x00D5DB18]:
    print(f"\n--- Around 0x{center:08X} ---")
    for va in range(center - 0x40, center + 0x50, 4):
        val = read_u32(va)
        ival = read_i32(va)
        s = read_cstr(val)
        refs = u32_text.get(va, [])
        print(f"  0x{va:08X}: 0x{val:08X} ({ival:6d}) {repr(s) if s else ''} {'REFS='+str([hex(x) for x in refs]) if refs else ''}")

# 2. Check all weapon/camo/attach/option entries in netfield tables (0x00D50000..0x00D60000)
print("\n=== Scanning 0x00D50000..0x00D60000 for netfield tables referenced by .text ===")
for va in range(0x00D50000, 0x00D60000, 4):
    refs = u32_text.get(va, [])
    if refs:
        v0 = read_u32(va)
        s0 = read_cstr(v0)
        if s0:
            print(f"  0x{va:08X} (refs={[hex(x) for x in refs[:4]]}): first={s0!r}")

# 3. Check all .text references to 0x021EA230 (to see element size and neighbor)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
print("\n=== Disasm at refs to 0x021EA230 ===")
for r in u32_text.get(0x021EA230, []):
    off = va2off(r - 8)
    print(f"  ref@0x{r:08X}:")
    for ins in md.disasm(data[off:off+24], r - 8):
        print(f"    0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")

# 4. Check what is at 0x0324CD88..0x0324D9A0 and its refs in detail
print("\n=== Disasm at refs to 0x0324CD88 (26 refs) ===")
for r in u32_text.get(0x0324CD88, []):
    off = va2off(r - 8)
    insns = list(md.disasm(data[off:off+20], r - 8))
    print(f"  ref@0x{r:08X}: " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in insns if i.address >= r - 6 and i.address <= r + 6))

# 5. Check plutonium-bootstrapper-win32.exe for pool[25], pool[30], pool[48] addresses and 0x0324CD88, 0x0324D990
BOOT = r"bin4047\plutonium-bootstrapper-win32.exe"
pe_b = pefile.PE(BOOT, fast_load=True)
ib_b = pe_b.OPTIONAL_HEADER.ImageBase
with open(BOOT, "rb") as f:
    bdata = f.read()

print("\n=== Scanning plutonium-bootstrapper-win32.exe for T6 weapon/attachment/pool addresses ===")
check_addrs = [
    (0x00D4AFD0, "DB_XAssetPoolSizes"),
    (0x00D4B390, "DB_XAssetPoolPtrs"),
    (0x00D4B034, "pool[25].size (weapon)"),
    (0x00D4B3F4, "pool[25].ptr (weapon)"),
    (0x014E1AD0, "pool[25] base (weapon)"),
    (0x00D4B048, "pool[30].size (attachmentunique)"),
    (0x00D4B408, "pool[30].ptr (attachmentunique)"),
    (0x015779E8, "pool[30] base (attachmentunique)"),
    (0x00D4B090, "pool[48].size (scriptparsetree)"),
    (0x00D4B450, "pool[48].ptr (scriptparsetree)"),
    (0x016D41F8, "pool[48] base (scriptparsetree)"),
    (0x0324CD88, "bg_weaponVariantDefs"),
    (0x0324D188, "bg_weaponHashTable"),
    (0x0324D990, "bg_lastParsedWeaponIndex"),
    (0x005C35B0, "BG_GetWeaponVariantDef"),
    (0x00955D60, "BG_SetupWeaponIndex"),
    (0x00950220, "BG_LoadWeaponVariantDef"),
    (0x005B7F30, "SaveRegisteredWeapons"),
]
for sec in pe_b.sections:
    if sec.SizeOfRawData == 0: continue
    sname = sec.Name.decode(errors="ignore").rstrip("\x00")
    so, ss = sec.PointerToRawData, sec.SizeOfRawData
    sva = ib_b + sec.VirtualAddress
    mvb = memoryview(bdata)[so:so+ss]
    for addr, desc in check_addrs:
        pat = struct.pack("<I", addr)
        pos = 0
        hits = []
        while True:
            idx = bdata.find(pat, so + pos, so + ss)
            if idx == -1: break
            hits.append(sva + (idx - so))
            pos = (idx - so) + 1
        if hits:
            print(f"  [{sname}] {desc} (0x{addr:08X}): {len(hits)} hits -> {[hex(x) for x in hits]}")
