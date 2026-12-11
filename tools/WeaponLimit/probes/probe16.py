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

# 1. Inspect the 0x400/0x800/0x1000/0x2400/0x24000 memset buffers
print("=== Memset buffers inspection ===")
bufs = [
    (0x0247A6E0, "0x400"),
    (0x02F5A510, "0x400"),
    (0x029D3C10, "0x400"),
    (0x011C0048, "0x400"),
    (0x029D6668, "0x1000"),
    (0x02F01A80, "0x1000"),
    (0x02F2FB50, "0x1000"),
    (0x02E7836C, "0x1000"),
    (0x029DF678, "0x1000"),
    (0x02E4DAC4, "0x2400"),
    (0x02E54360, "0x24000"),
    (0x032047A8, "0x800"),
    (0x02479EE0, "0x800"),
    (0x0320D720, "0x800"),
]
for va, sz in bufs:
    refs = u32_text.get(va, [])
    print(f"  0x{va:08X} (sz={sz}): {len(refs)} refs -> {[hex(x) for x in refs[:6]]}")
    for r in refs[:2]:
        fs = find_func_start(r)
        off = va2off(r - 8)
        ins_txt = " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+22], r - 8) if r - 6 <= i.address <= r + 6)
        print(f"    in func@0x{fs:08X}: {ins_txt}")

# 2. Check refs to 0x0324AD78, 0x0324ADF0, 0x0324BDE0, 0x0324AD60..AD74
print("\n=== Disasm around 0x0324AD78 refs ===")
for r in u32_text.get(0x0324AD78, []):
    fs = find_func_start(r)
    print(f"  ref@0x{r:08X} (func@0x{fs:08X}):")
    off = va2off(fs)
    for idx, ins in enumerate(md.disasm(data[off:off+0x120], fs)):
        print(f"    0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
        if idx > 55 or ins.mnemonic == "ret":
            break

# 3. Find callers of GetWeaponOption sub_508730, sub_42F1B0, sub_514C60, sub_5D0900, sub_5FDB30, sub_647400, sub_693F20
print("\n=== Callers of weaponOption getters (to find GetWeaponOptionImage / camo render!) ===")
for fva, nm in [
    (0x0042F1B0, "BG_GetWeaponOptionGroupName?"),
    (0x0045E0B0, "BG_IsWeaponOptionCamo?"),
    (0x00508730, "BG_GetWeaponOptionSubIndex"),
    (0x00514C60, "BG_GetWeaponOptionImage?"),
    (0x005D0900, "BG_GetWeaponOptionName?"),
    (0x005FDB30, "BG_GetWeaponOptionUnlockLvl?"),
    (0x00647400, "BG_GetWeaponOptionGroup"),
    (0x00693F20, "BG_GetNumWeaponOptionsInGroup"),
]:
    calls = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] == 0xE8:
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                calls.append(t_va + i)
    print(f"  {nm:32s} @ 0x{fva:08X}: {len(calls)} calls -> {[hex(x) for x in calls[:12]]}")

# 4. Also find all callers of 0x00502340 (maybe indirect/vtable/tail jmp? earlier probe13 found 0 direct E8 calls to 0x502340)
# Let's check E9 jmp and u32 refs to 0x00502340 or callers of 0x00502320 / 0x00502330
print("\n=== Checking refs/jumps to 0x00502340 / 0x00955530 ===")
for fva, nm in [(0x00502340, "WeaponOptions_LoadCSV"), (0x00955530, "BG_InitWeaponOptions")]:
    calls = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] in (0xE8, 0xE9):
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                calls.append((t_va + i, "jmp" if mv_t[i] == 0xE9 else "call"))
    print(f"  {nm} (0x{fva:08X}): calls={calls}, u32_refs={[hex(x) for x in u32_text.get(fva, [])]}")
