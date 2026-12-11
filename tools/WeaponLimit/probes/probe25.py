import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va): return pe.get_offset_from_rva(va - ib)
def off2va(off): return ib + pe.get_rva_from_offset(off)
def read_u32(va): return struct.unpack_from("<I", data, va2off(va))[0]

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

# 1. Check ALL references in .text to 0x0324D188, 0x0324CD88, 0x0324A158, 0x0324A558, 0x0324A958, 0x021EA230, 0x0113F208, 0x010A7E28
# Verify exact counts and neighboring variables!
print("=== Exact neighbor check after each weapon-indexed array ===")
arrays = [
    ("bg_weaponVariantDefs", 0x0324CD88, 256, 4),
    ("bg_weaponHashTable", 0x0324D188, 256, 8),
    ("bg_weaponDefs_A158", 0x0324A158, 256, 4),
    ("bg_weaponVariants_A558", 0x0324A558, 256, 4),
    ("bg_weaponVariants_A958", 0x0324A958, 256, 4),
    ("g_weaponRegistered_21EA230", 0x021EA230, 256, 4),
    ("cg_weaponSound_113F208", 0x0113F208, 256, 4),
]
for name, base, cap, esz in arrays:
    end = base + cap * esz
    refs = u32_text.get(base, [])
    nxt = [v for v in sorted(u32_text) if end <= v < end + 0x40]
    print(f"  {name:26s} 0x{base:08X}..0x{end:08X} (cap={cap}, esz={esz}, refs={len(refs)}): next_globals={[hex(x) for x in nxt[:6]]}")

# 2. Check all functions calling BG_GetWeaponDef (0x005225F0) or BG_GetWeaponVariantDef (0x005C35B0) for any OTHER array with cap=256 (0x400/0x800 bytes) or cap=1024!
# Specifically check `cmp reg, 0x100` / `cmp reg, 0xff` / `cmp reg, 0x400` across weapon functions
print("\n=== Checking `0x100` (256) comparisons in all 661 weapon-related functions ===")
core_funcs = [0x005C35B0, 0x005225F0, 0x004707B0, 0x00699500, 0x004C0080, 0x009502B0, 0x0054E430, 0x00526860, 0x00955D60, 0x00950220, 0x006E0CA0]
weapon_funcs = set(core_funcs)
for fva in core_funcs:
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                weapon_funcs.add(find_func_start(t_va + i))

for fs in sorted(weapon_funcs):
    off = va2off(fs)
    cur = off
    while cur < min(t_end, off + 0x4000) - 1 and not (data[cur] == 0xCC and data[cur+1] == 0xCC):
        cur += 1
    for ins in md.disasm(data[off:cur], fs):
        if ins.mnemonic == "cmp" and ("0x100" in ins.op_str or "0xff" in ins.op_str or "0x400" in ins.op_str or "0x3ff" in ins.op_str):
            print(f"  0x{ins.address:08X} (func@0x{fs:08X}): {ins.mnemonic} {ins.op_str}")

# 3. Also check if there is ANY 0x400 (1024) or 0x800 (2048) array for attachmentunique!
# Check all callers of 0x004878C0 (get attachment name by index < 30), 0x00498D20, 0x00681F00, 0x00955CD0, 0x00955D10
# and check all refs to 0x0104B8E0 (attachment name table!) and 0x0104E240 (weapon asset field table)
print("\n=== Checking attachment tables (0x0104B8E0, 0x0324B750, 0x0324AD78) ===")
for va, nm in [(0x0104B8E0, "g_attachmentNames[30]"), (0x0324B750, "g_attachmentInfo[30]"), (0x0324AD78, "g_attachmentHashes[30]")]:
    refs = u32_text.get(va, [])
    print(f"  {nm} (0x{va:08X}): {len(refs)} refs -> {[hex(x) for x in refs[:8]]}")
