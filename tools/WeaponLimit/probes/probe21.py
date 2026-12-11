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

def find_calls(fva):
    res = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                res.append(t_va + i)
    return res

def find_func_start(va):
    off = va2off(va)
    cur = off
    while cur > t_off + 2:
        if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
            return off2va(cur)
        cur -= 1
    return va - 0x80

print("=== Callers of camo/weaponOptions runtime funcs ===")
for fva, nm in [
    (0x005A65F0, "WeaponCamo_Validate?"),
    (0x005DDA40, "WeaponOptions_DebugStr?"),
    (0x00481090, "WeaponCamo_GetMaterial?"),
    (0x00437760, "WeaponCamo_GetPattern?"),
    (0x00956350, "0x00956350 (0x0324EEB8)"),
    (0x00955670, "0x00955670"),
    (0x004CD3F0, "BG_GetWeaponDef2? (0x324A158)"),
]:
    cs = find_calls(fva)
    print(f"  {nm:32s} @ 0x{fva:08X}: {len(cs)} calls -> {[hex(x) for x in cs]}")

# Check all refs to 0x0324A158, 0x0324A558, 0x0324A958 and what functions call 0x004CD3F0 or index those 3 tables
print("\n=== All refs to 0x0324A158 / 0x0324A558 / 0x0324A958 ===")
for va, nm in [(0x0324A158, "tbl_A158"), (0x0324A558, "tbl_A558"), (0x0324A958, "tbl_A958")]:
    refs = u32_text.get(va, [])
    print(f"  {nm} (0x{va:08X}): {len(refs)} refs -> {[(hex(x), hex(find_func_start(x))) for x in refs]}")

# Check all refs to 0x0324EE2C & 0x0324EEB8
for va, nm in [(0x0324EE2C, "cnt_EE2C"), (0x0324EEB8, "tbl_EEB8")]:
    refs = u32_text.get(va, [])
    print(f"  {nm} (0x{va:08X}): {len(refs)} refs -> {[(hex(x), hex(find_func_start(x))) for x in refs]}")

# Check all 26-bit Weapon struct bitfield functions: look for `and ..., 0xff` + `shr ..., 8` + `and ..., 0x3f`
# Let's check callers of 0x004A6D50, 0x006D2B60, 0x00950940, 0x00950BD0, and search for `shr reg, 0x14` / `shr reg, 0xe` / `and reg, 0x3f` in 0x00950000..0x00956000
print("\n=== Weapon bitfield operations in 0x00950000..0x00955500 ===")
cur = va2off(0x00950000)
end = va2off(0x00955500)
for ins in md.disasm(data[cur:end], 0x00950000):
    s = f"{ins.mnemonic} {ins.op_str}"
    if any(k in s for k in ("0x3f", "0xff", "0x14", "0xe", "0x1a")):
        if ins.mnemonic in ("and", "shr", "shl"):
            print(f"  0x{ins.address:08X} (func@0x{find_func_start(ins.address):08X}): {s}")
