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

# 1. Check 0x004D22D0 (around 0x0113F648..0x0113FFC8) - what is it indexing?
print("=== Disasm 0x004D22D0..0x004D2400 ===")
off = va2off(0x004D22D0)
for idx, ins in enumerate(md.disasm(data[off:off+0x120], 0x004D22D0)):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
    if idx > 55: break

# 2. Check 0x0324D988 / 0x0324D98C / 0x0324D990 / 0x0324D994 / 0x0324D998 raw initial values in PE
print("\n=== Initial PE bytes at 0x0324D988..0x0324D9A0 ===")
for va in range(0x0324D988, 0x0324D9A0, 4):
    try:
        v = read_u32(va)
    except Exception:
        v = -1  # .bss
    print(f"  0x{va:08X}: {v}")

# 3. Check ALL functions that have `cmp reg, 0x100` or `cmp reg, 0xff` or `cmp reg, 0x400`
# within 0x00950000..0x00958000 and 0x005C35B0 callers / 0x004707B0 callers
# Specifically check `0x004DA880`, `0x005B7F30`, `0x00685F60`, `0x00839DF0`, `0x00955D60`
print("\n=== Exact instructions in BG_SetupWeaponIndex (0x00955D60) ===")
off = va2off(0x00955D60)
for ins in md.disasm(data[off:off+0x70], 0x00955D60):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
    if ins.mnemonic == "ret": break

print("\n=== Exact instructions in BG_FindWeaponIndexForName (0x00699500) ===")
off = va2off(0x00699500)
for ins in md.disasm(data[off:off+0x90], 0x00699500):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
    if ins.mnemonic == "ret": break

print("\n=== Exact instructions in BG_GetWeaponVariantDef (0x005C35B0) & BG_GetWeaponDef (0x005225F0) & BG_GetNumWeapons (0x004707B0) ===")
for va, nm in [(0x005C35B0, "BG_GetWeaponVariantDef"), (0x005225F0, "BG_GetWeaponDef"), (0x004707B0, "BG_GetNumWeapons")]:
    print(f"  -- {nm} --")
    off = va2off(va)
    for ins in md.disasm(data[off:off+0x20], va):
        print(f"    0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
        if ins.mnemonic == "ret": break

# 4. Check ALL callers of BG_SetupWeaponIndex (0x00955D60) and BG_LoadWeaponVariantDef (0x00950220)
for fva, nm in [(0x00955D60, "BG_SetupWeaponIndex"), (0x00950220, "BG_LoadWeaponVariantDef")]:
    calls = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                calls.append(t_va + i)
    print(f"\n  calls/jmps to {nm} (0x{fva:08X}): {[hex(x) for x in calls]} | u32_refs={[hex(x) for x in u32_text.get(fva, [])]}")
