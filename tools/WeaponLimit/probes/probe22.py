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
md.detail = True

def find_func_start(va):
    off = va2off(va)
    cur = off
    while cur > t_off + 2:
        if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
            return off2va(cur)
        cur -= 1
    return va - 0x80

# 1. Check configstrings around 0x92A (2346) .. 0xA2A (2602)
print("=== Configstring base 0x92A (CS_WEAPONS) and neighbors ===")
for val in [0x92A, 0xA2A, 0xA29, 0x929, 0x436, 0x636]:
    refs = u32_text.get(val, [])
    print(f"  imm 0x{val:X} ({val}): {len(refs)} refs -> {[(hex(x), hex(find_func_start(x))) for x in refs[:10]]}")

# 2. Check ALL indexed tables in .data referenced with scale=4 or scale=8 in the entire .text
# where index is masked by `and ..., 0xff` OR compared to `0x100` / `0x400` within +/- 32 bytes!
print("\n=== Scanning ALL .text for [reg*k + disp] near `and reg, 0xff` / `cmp reg, 0x100` / `cmp reg, 0x400` ===")
# Let's check specifically around 0x00400000..0x00960000 in functions that touch 0x324xxxx or 0x10a7e28 or 0x113f208 or 0x21ea230 or 0x2e1a280
for addr, desc in [
    (0x0324CD88, "bg_weaponVariantDefs[256]"),
    (0x0324D188, "bg_weaponHashTable[256]"),
    (0x0324D990, "bg_lastParsedWeaponIndex"),
    (0x0324D994, "bg_weapon? (0x0324D994)"),
    (0x0324A158, "bg_weaponDefs_A158[256]"),
    (0x0324A558, "bg_weaponVariants_A558[256]"),
    (0x0324A958, "bg_weaponVariants_A958[256]"),
    (0x0324AD58, "cnt_A158 (0x0324AD58)"),
    (0x0324AD60, "g_weaponOptionGroupCounts[6]"),
    (0x0324ADF0, "g_weaponOptionGroupTable[6][100]"),
    (0x0324BDE0, "g_weaponOptions[100]"),
    (0x0324EE2C, "cnt_EE2C"),
    (0x0324EEB8, "tbl_EEB8"),
    (0x021EA230, "g_weaponPrecached_21EA230[256]"),
    (0x0113F208, "cg_weaponSound_113F208[256]"),
    (0x010A7E28, "cg_weaponsArray[localClient] (ptr->256*0x24)"),
    (0x01151150, "cg_weaponOptionsCSV (0x1208 bytes)"),
    (0x0323ED90, "bg_itemInfo[256] (0x8C each)"),
    (0x029862A0, "bg_itemFlags[256] (8B each)"),
    (0x02E1A280, "cg_entities / cgs?"),
]:
    refs = u32_text.get(addr, [])
    funcs = sorted(set(find_func_start(r) for r in refs))
    print(f"  {desc:42s} @ 0x{addr:08X}: {len(refs):3d} refs across {len(funcs):2d} funcs")

# 3. Inspect 0x024E5696, 0x024E582A, 0x0324EEB8, 0x0324D994, 0x0113F610, 0x021EA634, 0x0324CD80, 0x0324CD84
print("\n=== Neighbor & mysterious globals inspection ===")
for va, nm in [(0x0324D994, "0x0324D994"), (0x0113F610, "0x0113F610"), (0x021EA634, "0x021EA634"),
               (0x024E5696, "0x024E5696"), (0x024E582A, "0x024E582A"), (0x0324EEB8, "0x0324EEB8")]:
    refs = u32_text.get(va, [])
    print(f"  {nm} ({len(refs)} refs):")
    for r in refs[:3]:
        fs = find_func_start(r)
        off = va2off(r - 12)
        txt = " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+28], r-12) if r-8 <= i.address <= r+8)
        print(f"    func@0x{fs:08X}: {txt}")

# 4. Check ALL 0x1A8 (sizeof WeaponAttachmentUnique) and `attachmentunique` (pool[30]) usages!
# Wait: does any function compare a counter against 0x400 (1024) or 0x800 (2048) in weapon/attachment code?
print("\n=== Searching for `0x400` (1024) / `0x3ff` / `0x800` (2048) in weapon/attachment functions ===")
# Find all `cmp ..., 0x400`, `cmp ..., 0x3ff`, `cmp ..., 0x800`, `cmp ..., 0x100` in 0x00401000..0x00B54000?
# Wait: better to scan functions referencing 0x0324xxxx or 0x014E1AD0 or 0x015779E8 or weapon functions!
# Also scan for `0x1a8` (424, sizeof attachmentunique) or `0x2cc` (716, sizeof weaponvariantdef) in .text!
for sz_imm, nm in [(0x1a8, "0x1A8 (sizeof WeaponAttachmentUnique)"), (0x2cc, "0x2CC (sizeof WeaponVariantDef)"), (0x1358, "0x1358 (sizeof WeaponFullDef)")]:
    refs = u32_text.get(sz_imm, [])
    print(f"  {nm}: {len(refs)} refs -> {[(hex(x), hex(find_func_start(x))) for x in refs[:10]]}")

# 5. Check BG_Unlockables / CAC class sets: how do class sets store weapons?
print("\n=== CAC / Class Sets / Stats weapon storage ===")
for pat in [b"cacLoadouts", b"customclass", b"class_mp", b"statsTable", b"statstable"]:
    pos = 0
    while True:
        idx = data.find(pat, pos)
        if idx == -1: break
        nul = data.rfind(b"\x00", max(0, idx-32), idx)
        ss = nul + 1 if nul != -1 else idx
        se = data.find(b"\x00", idx, idx+64)
        va = off2va(ss)
        print(f"  str@0x{va:08X} {data[ss:se]!r} refs={[hex(x) for x in u32_text.get(va, [])[:6]]}")
        pos = idx + len(pat)
