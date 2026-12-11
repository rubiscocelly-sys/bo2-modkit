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

# 1. Disassemble all refs to 0x010A7E28 and 0x021EA230 and 0x021EA630/634
print("=== Disasm refs to 0x010A7E28 ===")
for r in u32_text.get(0x010A7E28, []):
    off = va2off(r - 12)
    print(f"  ref@0x{r:08X}: " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+28], r - 12) if r - 8 <= i.address <= r + 8))

print("\n=== Disasm refs to 0x021EA230 & 0x021EA630 & 0x021EA634 ===")
for addr in [0x021EA230, 0x021EA630, 0x021EA634]:
    print(f"  -- 0x{addr:08X} --")
    for r in u32_text.get(addr, [])[:8]:
        off = va2off(r - 10)
        print(f"    ref@0x{r:08X}: " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+24], r - 10) if r - 8 <= i.address <= r + 8))

# 2. Check refs to 0x0324A158, 0x0324A558, 0x0324A958, 0x0324AD58, 0x0324AD60..AD74, 0x0324ADF0, 0x0324BDE0..BE04
print("\n=== Exact disasm of 0x0324A158 / 0x0324A558 / 0x0324A958 ===")
for addr in [0x0324A158, 0x0324A558, 0x0324A958]:
    print(f"  -- 0x{addr:08X} ({len(u32_text.get(addr, []))} refs) --")
    for r in u32_text.get(addr, []):
        off = va2off(r - 8)
        print(f"    ref@0x{r:08X}: " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+20], r - 8) if r - 6 <= i.address <= r + 6))

# 3. Check all refs to 0x0113F208 and 0x02E1A280 (from SaveRegisteredWeapons neighbor)
print("\n=== Refs to 0x0113F208 & 0x02E1A280 ===")
for addr in [0x0113F208, 0x02E1A280]:
    print(f"  -- 0x{addr:08X} ({len(u32_text.get(addr, []))} refs) --")
    for r in u32_text.get(addr, [])[:15]:
        off = va2off(r - 8)
        print(f"    ref@0x{r:08X}: " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+20], r - 8) if r - 6 <= i.address <= r + 6))

# 4. Scan .text for ALL indexed memory operands `[reg*4 + disp]` or `[reg*8 + disp]` where disp is in .data (0x00D42000..0x043A7C04)
# AND check which ones appear in weapon/attachment functions (e.g. functions calling BG_GetWeaponVariantDef, BG_GetWeaponDef, BG_GetNumWeapons, or near weapon code)!
# Even better: check ALL functions that call 0x005C35B0 (BG_GetWeaponVariantDef) or 0x005225F0 (BG_GetWeaponDef) or 0x004707B0 (BG_GetNumWeapons)
# or check ALL `0x400`/`0x800`/`0x100` memsets!
print("\n=== Searching memset(addr, 0, 0x400/0x800/0x1000/0x2400) near weapon functions ===")
# Find calls to memset (0x00A72F60) with push 0x400 / 0x800 / 0x1000
for i in range(0, len(mv_t) - 4):
    if mv_t[i] == 0xE8:
        rel = struct.unpack_from("<i", mv_t, i + 1)[0]
        if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == 0x00A72F60:
            cva = t_va + i
            insns = list(md.disasm(data[va2off(cva-20):va2off(cva)+6], cva-20))
            txt = " ; ".join(f"{x.mnemonic} {x.op_str}" for x in insns[-5:])
            if any(k in txt for k in ("0x400", "0x800", "0x1000", "0x2400", "0x900")):
                # check if destination is a global in .data
                for x in insns[-5:]:
                    if x.mnemonic == "push" and x.op_str.startswith("0x") and len(x.op_str) >= 8:
                        val = int(x.op_str, 16)
                        if 0x00D42000 <= val <= 0x043A7C04:
                            print(f"  memset@0x{cva:08X}: {txt}")
                            break
