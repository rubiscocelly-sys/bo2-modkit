import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va): return pe.get_offset_from_rva(va - ib)
def off2va(off): return ib + pe.get_rva_from_offset(off)
def read_u32(va): return struct.unpack_from("<I", data, va2off(va))[0]

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

# 1. Check 0x00690FF7 context in t6mp.exe
print("=== 0x00690F90..0x00691060 in t6mp.exe ===")
off = va2off(0x00690F90)
for ins in md.disasm(data[off:off+0xD0], 0x00690F90):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")

# 2. Check 0x005AAFD0..0x005AB260 in t6mp.exe
print("\n=== 0x005AB070..0x005AB240 in t6mp.exe ===")
off = va2off(0x005AB070)
for ins in md.disasm(data[off:off+0x1D0], 0x005AB070):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")

# 3. Check 0x004AC680..0x004AC720 in t6mp.exe (patched by Plutonium!)
print("\n=== 0x004AC670..0x004AC710 in t6mp.exe ===")
off = va2off(0x004AC670)
for ins in md.disasm(data[off:off+0xA0], 0x004AC670):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")

# 4. Finish Plutonium 0x13997490..0x13997650
BOOT = r"bin4047\plutonium-bootstrapper-win32.exe"
pe_b = pefile.PE(BOOT, fast_load=True)
ib_b = pe_b.OPTIONAL_HEADER.ImageBase
with open(BOOT, "rb") as f:
    bdata = f.read()
def bva2off(va): return pe_b.get_offset_from_rva(va - ib_b)

print("\n=== Plutonium 0x13997490..0x13997680 ===")
boff = bva2off(0x13997490)
for ins in md.disasm(bdata[boff:boff+0x1F0], 0x13997490):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
    if ins.mnemonic == "ret":
        break

# 5. Check all refs to 0x015779E8 (pool[30] attachmentunique), 0x014334D8 (pool[31] weaponcamo), 0x017A5688 (pool[29] attachment)
# Also check DB_EnumXAssets / DB_FindXAssetHeader calls with type 0x1E (30) and 0x1F (31)
text_sec = [s for s in pe.sections if s.Name.startswith(b".text")][0]
t_off, t_end = text_sec.PointerToRawData, text_sec.PointerToRawData + text_sec.SizeOfRawData
t_va = ib + text_sec.VirtualAddress
mv_t = memoryview(data)[t_off:t_end]
u32_text = {}
for i in range(0, len(mv_t) - 3):
    v = struct.unpack_from("<I", mv_t, i)[0]
    u32_text.setdefault(v, []).append(t_va + i)

print("\n=== Checking refs to pool[29], pool[30], pool[31], pool[48] bases ===")
for addr, desc in [(0x017A5688, "pool[29] attachment"), (0x015779E8, "pool[30] attachmentunique"),
                   (0x014334D8, "pool[31] weaponcamo"), (0x016D41F8, "pool[48] scriptparsetree")]:
    print(f"  {desc} (0x{addr:08X}): {[hex(x) for x in u32_text.get(addr, [])]}")

# Check all calls to DB_FindXAssetHeader (0x6F9030), DB_IsXAssetDefault (0x4F3F70), DB_EnumXAssets (0x5EB580), DB_GetAllXAssetOfType (0x68BA80), DB_FindXAssetEntry (0x7FD5B0), sub_6BC410
print("\n=== Calls to asset lookup funcs with type 0x1D (29), 0x1E (30), 0x1F (31) ===")
for fva, fnm in [(0x006F9030, "DB_FindXAssetHeader"), (0x006BC410, "DB_XAssetExists?"), (0x005EB580, "DB_EnumXAssets"), (0x0068BA80, "DB_GetAllXAssetOfType")]:
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] == 0xE8:
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == fva:
                cva = t_va + i
                insns = list(md.disasm(data[va2off(cva-18):va2off(cva)+6], cva-18))
                for ins in insns:
                    if ins.mnemonic == "push" and ins.op_str in ("0x1d", "0x1e", "0x1f", "0x19", "0x30"):
                        print(f"  {fnm} @ 0x{cva:08X} (push {ins.op_str}): " + " ; ".join(f"{x.mnemonic} {x.op_str}" for x in insns[-5:]))
                        break
