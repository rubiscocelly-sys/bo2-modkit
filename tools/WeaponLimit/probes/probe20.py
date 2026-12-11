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

def find_func_start(va):
    off = va2off(va)
    cur = off
    while cur > t_off + 2:
        if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
            return off2va(cur)
        cur -= 1
    return va - 0x80

# 1. Check what is at 0x00D48958 (in 0x007DCE80) and 0x0113F648..0x01140878 (in 0x004D22D0) and 0x01140878 (464 refs!)
print("=== Inspecting 0x004D22D0 and 0x01140878 ===")
for r in u32_text.get(0x01140878, [])[:10]:
    off = va2off(r - 8)
    print(f"  0x01140878 ref@0x{r:08X} (func@0x{find_func_start(r):08X}): " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+20], r-8) if r-6 <= i.address <= r+6))

# 2. Check ALL occurrences of cmp xx, 0x100 / 0xff / 0x400 / 0x3ff / 0x800 in weapon functions
# Let's check functions in 0x00950000..0x00958000 (BG_Weapon* area!)
print("\n=== Functions in 0x00950000..0x00958000 ===")
cur = va2off(0x00950000)
end = va2off(0x00958000)
while cur < end:
    # find next non-CC
    while cur < end and data[cur] == 0xCC:
        cur += 1
    if cur >= end: break
    fs = off2va(cur)
    # find end
    fe_off = cur
    while fe_off < end - 1 and not (data[fe_off] == 0xCC and data[fe_off+1] == 0xCC):
        fe_off += 1
    # check for interesting constants or .data refs
    hits = []
    for ins in md.disasm(data[cur:fe_off], fs):
        s = f"{ins.mnemonic} {ins.op_str}"
        if any(k in s for k in ("0x100", "0xff", "0x400", "0x3ff", "0x800", "0x324", "0x154", "0x158", "0x1e", "0x1f", "0x19")):
            hits.append(f"0x{ins.address:08X}: {s}")
    if hits:
        print(f"  func@0x{fs:08X} (sz=0x{fe_off-cur:X}):")
        for h in hits[:8]:
            print(f"    {h}")
    cur = fe_off + 2

# 3. Check 0x00656790 callers and 0x004746B0 callers and 0x0065F940 callers (WeaponAttachmentUnique loading)
print("\n=== Callers of attachmentUnique parsers ===")
for fva, nm in [(0x00656790, "BG_LoadWeaponVariantDef_Internal"), (0x0065F940, "BG_ParseWeaponAttachmentUnique?"), (0x004746B0, "BG_MergeAttachmentUnique?")]:
    calls = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                calls.append(t_va + i)
    print(f"  {nm} (0x{fva:08X}): {[hex(x) for x in calls]}")
