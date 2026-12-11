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

# 1. Check 0x01150000..0x01153500 (around 0x01151150 weaponoptions.csv struct, size 0x1208 -> ends 0x01152358!)
print("=== Refs in .text to 0x01150000..0x01153500 ===")
for v in sorted(u32_text):
    if 0x01150000 <= v <= 0x01153500:
        print(f"  0x{v:08X}: {len(u32_text[v]):3d} refs -> {[hex(x) for x in u32_text[v][:8]]}")

# 2. Find actual function start of 0x00955530 and its callers, plus callers of 0x00536CC0
for va in [0x00955530, 0x00536CC0]:
    fs = find_func_start(va)
    calls = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fs:
                calls.append(t_va + i)
    print(f"  func@0x{fs:08X} (for 0x{va:08X}): calls={[hex(x) for x in calls]}")

# 3. Check all refs to 0x0113F208..0x0113F610, 0x021EA230, 0x02367D34, 0x03249BE8, 0x0324A158, 0x0324A558, 0x0324A958, 0x0324CD88, 0x0324D188
# Also check 0x01049040, 0x01049180, 0x01049950, 0x01049968, 0x00D48958, 0x00D4D058, 0x024E5696, 0x024E582A, 0x02E2FF80, 0x030D08C4
print("\n=== Checking key static arrays ===")
for addr, desc in [
    (0x00D48958, "0x00D48958"),
    (0x00D4D058, "0x00D4D058"),
    (0x01049950, "0x01049950"),
    (0x01049968, "0x01049968"),
    (0x02367D34, "0x02367D34"),
    (0x024E5696, "0x024E5696"),
    (0x024E582A, "0x024E582A"),
    (0x02E2FF80, "0x02E2FF80"),
    (0x030D08C4, "0x030D08C4"),
    (0x03249BE8, "0x03249BE8"),
]:
    refs = u32_text.get(addr, [])
    print(f"  {desc}: {len(refs)} refs -> {[hex(x) for x in refs[:6]]}")
    for r in refs[:2]:
        off = va2off(r - 8)
        txt = " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+20], r-8) if r-6 <= i.address <= r+6)
        print(f"    {txt}")

# 4. Check what is in .text referencing 0x0324A958 + 0x400 = 0x0324AD58..0x0324CD88 (exact addresses and sizes!)
# Let's inspect all callers of sub_486710, sub_525260, sub_5E8D20, sub_488820, sub_624D20, sub_6E0CA0
print("\n=== Check callers of 0x006E0CA0 and its 5 subfunctions ===")
for fva, nm in [(0x006E0CA0, "0x006E0CA0"), (0x005E8D20, "0x005E8D20"), (0x00488820, "0x00488820"),
                (0x00624D20, "0x00624D20"), (0x00486710, "0x00486710"), (0x00525260, "0x00525260")]:
    calls = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                calls.append(t_va + i)
    print(f"  {nm}: {len(calls)} calls -> {[hex(x) for x in calls]}")
