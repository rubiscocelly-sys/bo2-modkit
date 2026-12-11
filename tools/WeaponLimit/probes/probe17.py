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

def find_func_end(fs):
    off = va2off(fs)
    cur = off
    limit = min(t_end, off + 0x4000)
    while cur < limit - 2:
        if data[cur] == 0xCC and data[cur + 1] == 0xCC:
            return off2va(cur)
        cur += 1
    return off2va(limit)

# 1. Inspect 0x00536C50..0x00536CE0 (where jmp 0x502340 is!)
print("=== 0x00536C60..0x00536CE0 ===")
off = va2off(0x00536C60)
for ins in md.disasm(data[off:off+0x80], 0x00536C60):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")

# 2. Check all functions calling core weapon APIs and find ALL indexed .data globals in them
core_funcs = [
    0x005C35B0,  # BG_GetWeaponVariantDef
    0x005225F0,  # BG_GetWeaponDef
    0x004707B0,  # BG_GetNumWeapons
    0x00699500,  # BG_FindWeaponIndexForName
    0x004C0080,  # BG_GetWeaponIndexForName
    0x009502B0,  # BG_GetWeaponName
    0x0054E430,  # CG_RegisterWeapon
    0x00526860,  # G_RegisterWeapon
    0x00955D60,  # BG_SetupWeaponIndex
    0x00950220,  # BG_LoadWeaponVariantDef
    0x006E0CA0,  # BG_RegisterWeaponVariantTables
    0x00955530,  # BG_InitWeaponOptions
]

weapon_funcs = set()
for fva in core_funcs:
    weapon_funcs.add(fva)
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                cva = t_va + i
                weapon_funcs.add(find_func_start(cva))

print(f"\n=== Found {len(weapon_funcs)} weapon-related functions; scanning for indexed .data globals ===")
data_lo, data_hi = 0x00D42000, 0x043A7C04
indexed_globals = {}  # disp -> list of (func_va, insn_va, scale, insn_str)

for fs in sorted(weapon_funcs):
    fe = find_func_end(fs)
    off = va2off(fs)
    sz = fe - fs
    if sz <= 0 or sz > 0x4000:
        continue
    for ins in md.disasm(data[off:off+sz], fs):
        for op in ins.operands:
            if op.type == capstone.x86.X86_OP_MEM:
                disp = op.mem.disp & 0xFFFFFFFF
                if data_lo <= disp <= data_hi and (op.mem.index != 0 or op.mem.base != 0):
                    # record indexed access (or base+disp)
                    indexed_globals.setdefault(disp, []).append((fs, ins.address, op.mem.scale, f"{ins.mnemonic} {ins.op_str}"))
            elif op.type == capstone.x86.X86_OP_IMM:
                imm = op.imm & 0xFFFFFFFF
                if data_lo <= imm <= data_hi:
                    # e.g. push/mov reg, imm32 (table base)
                    indexed_globals.setdefault(imm, []).append((fs, ins.address, 0, f"{ins.mnemonic} {ins.op_str}"))

print(f"Total distinct .data addresses in weapon funcs: {len(indexed_globals)}")
# Filter to those with scale > 0 or base/index or >=2 refs, and sort by address
for disp in sorted(indexed_globals):
    entries = indexed_globals[disp]
    # check if any has scale >= 1 (array access) or imm base used with memset/etc
    has_idx = any(e[2] >= 1 for e in entries)
    if has_idx:
        total_refs = len(u32_text.get(disp, []))
        sample = entries[0]
        print(f"  0x{disp:08X} (all_text_refs={total_refs:3d}, weap_hits={len(entries):2d}, scale={sample[2]}): func=0x{sample[0]:08X} @ 0x{sample[1]:08X}: {sample[3]}")

# 3. Also check all occurrences of 0xFC0000FF and 0xFFFFFF00 / 0xFFFFFF01 in .text (Weapon bitfield!)
print("\n=== Weapon bitfield mask occurrences ===")
for mask, desc in [(0xFC0000FF, "0xFC0000FF (weaponIdx + upper flags)"), (0xFFFFFF00, "0xFFFFFF00"), (0xFFFFFF01, "0xFFFFFF01")]:
    refs = u32_text.get(mask, [])
    print(f"  {desc}: {len(refs)} refs -> {[hex(x) for x in refs[:20]]}")
