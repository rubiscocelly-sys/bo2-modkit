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

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# 1. Inspect 0x01151150..0x01152360 (WeaponOptions CSV struct!)
print("=== 0x01151150..0x01152360 refs ===")
for v in sorted(u32_text):
    if 0x01151150 <= v <= 0x01152360:
        print(f"  0x{v:08X} (+0x{v-0x01151150:04X}): {len(u32_text[v]):2d} refs -> {[hex(x) for x in u32_text[v][:8]]}")

# 2. Check DB_GetXAssetSizeHandlers (around 0x00D4B0C0..0x00D4B570) and what struct size attachmentunique (pool[30]) and weapon (pool[25]) have!
# Remember DB_AllocXAsset or listassetpool called dat_129b6a24 (XAssetType -> size)
print("\n=== Checking DB_GetXAssetSize / pool[25] / pool[30] / pool[48] ===")
for idx in [25, 29, 30, 31, 48]:
    nm = read_cstr(read_u32(0x00D4A8F0 + idx * 4))
    sz = read_u32(0x00D4AFD0 + idx * 4)
    pt = read_u32(0x00D4B390 + idx * 4)
    fn_init = read_u32(0x00D4B0C0 + idx * 4)
    fn_free = read_u32(0x00D4B2A0 + idx * 4) if idx * 4 < 0xF0 else 0
    print(f"  idx={idx:2d} ({nm}): size={sz}, ptr=0x{pt:08X}, initFn=0x{fn_init:08X}, freeFn=0x{fn_free:08X}")

# 3. Disassemble initFn for pool[25] (weapon) and pool[30] (attachmentunique) and pool[48] (scriptparsetree)
for idx in [25, 30, 48]:
    fn_init = read_u32(0x00D4B0C0 + idx * 4)
    print(f"\n--- pool[{idx}] initFn @ 0x{fn_init:08X} ---")
    off = va2off(fn_init)
    for ins in md.disasm(data[off:off+0x60], fn_init):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
        if ins.mnemonic == "ret":
            break

# 4. Check what `BG_GetWeaponVariantDef` / `BG_SetupWeaponIndex` / `0x0054E430` / `0x00526860` / `0x004686B0` / `0x006E0CA0` index
# Also search for `0x324A154`, `0x324A150`, `0x324AD58` and `0x01151150` (and check what happens in-game with camos!)
print("\n=== Checking WeaponCamo in-game lookup (0x01151150 and pool[31] weaponcamo) ===")
for r in u32_text.get(0x01151150, []) + u32_text.get(0x01151550, []) + u32_text.get(0x01151554, []) + u32_text.get(0x01152354, []):
    off = va2off(r - 12)
    print(f"  ref@0x{r:08X}: " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+28], r-12) if r-8 <= i.address <= r+8))

# 5. Check ALL occurrences of `cmp ..., 0x100` or `cmp ..., 0xff` or `cmp ..., 0x400` in functions around 0x00400000..0x00960000 that reference `0x324...` or weapon getters!
print("\n=== Searching 0x0324CD80 / 0x0324B750 / 0x0324B780 (attachments) & 0x1E (30) vs 0x400 (1024) ===")
# Check where WeaponAttachmentUnique fields (+0x154, +0x158) or pool[30] are used!
# In 0x00656790 / 0x00956140, how are attachmentunique assets loaded and indexed?
# Let's check 0x006BC410 and 0x004878C0 and 0x00492900 and 0x00955CD0 and 0x00955D10!
for addr in [0x00955CD0, 0x00955D10, 0x006D2B60]:
    print(f"\n--- 0x{addr:08X} ---")
    off = va2off(addr)
    for ins in md.disasm(data[off:off+0x50], addr):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
        if ins.mnemonic == "ret":
            break
