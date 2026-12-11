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

# 1. Check 0x010A7E28 (from CG_RegisterWeapon 0x54E430!) and its references
print("=== Refs to 0x010A7E28 and nearby ===")
for v in sorted(u32_text):
    if 0x010A7E00 <= v <= 0x010A8000:
        print(f"  0x{v:08X}: {len(u32_text[v]):3d} refs -> {[hex(x) for x in u32_text[v][:10]]}")

# Inspect disasm around 0x010A7E28 refs
for r in u32_text.get(0x010A7E28, []):
    off = va2off(r - 10)
    print(f"  ref@0x{r:08X}: " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+24], r - 10)))

# 2. Check all callers of BG_GetWeaponVariantDef (0x5C35B0) and BG_GetWeaponDef (0x5225F0) and BG_LoadWeaponVariantDef (0x950220)
# Wait: also scan for ALL functions that index a static array with (idx & 0xFF) or weapon index!
# Let's check 0x004A13F0, 0x00530E70, 0x00A03FF0 (callers of 0x00468020 = weaponoptions!)
# Also check what is at 0x0324AD60..0x0324C480 in .data (raw hex / pointers)
print("\n=== Checking .data refs around 0x0324AD58..0x0324CD88 ===")
for v in sorted(u32_text):
    if 0x0324AD50 <= v <= 0x0324CD90:
        print(f"  0x{v:08X}: {len(u32_text[v]):3d} refs -> {[hex(x) for x in u32_text[v][:6]]}")

# 3. Check 0x00416830 (called at end of 0x005DE4A0), 0x00550110, 0x004BE220 (uses 0x029862A0)
# Wait: what is 0x029862A0? Let's inspect 0x005DE4A0 start and 0x004BE220!
print("\n=== Check 0x005DE4A0 start and 0x004BE220 ===")
for addr in [0x005DE4A0, 0x004BE220]:
    off = va2off(addr)
    print(f"  --- 0x{addr:08X} ---")
    for ins in md.disasm(data[off:off+0x80], addr):
        print(f"    0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
