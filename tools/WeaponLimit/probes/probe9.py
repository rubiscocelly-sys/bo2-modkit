import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va): return pe.get_offset_from_rva(va - ib)
def off2va(off): return ib + pe.get_rva_from_offset(off)
def read_u32(va): return struct.unpack_from("<I", data, va2off(va))[0]
def read_cstr(va, maxlen=128):
    if va < ib: return None
    try: off = va2off(va)
    except Exception: return None
    if off < 0 or off >= len(data): return None
    end = data.find(b"\x00", off, off + maxlen)
    if end == -1: end = off + maxlen
    raw = data[off:end]
    if all(0x20 <= b < 0x7F for b in raw) and len(raw) > 0:
        return raw.decode("ascii")
    return None

text_sec = [s for s in pe.sections if s.Name.startswith(b".text")][0]
t_off, t_end = text_sec.PointerToRawData, text_sec.PointerToRawData + text_sec.SizeOfRawData
t_va = ib + text_sec.VirtualAddress
mv_t = memoryview(data)[t_off:t_end]
u32_text = {}
for i in range(0, len(mv_t) - 3):
    v = struct.unpack_from("<I", mv_t, i)[0]
    u32_text.setdefault(v, []).append(t_va + i)

# 1. Check calls to 0x0054B730 and refs to 0x029EF000 (UIExpression ID mapping)
print("=== UIExpression registration (0x0054B730 & 0x029EF000) ===")
calls_54b730 = []
for i in range(0, len(mv_t) - 4):
    if mv_t[i] == 0xE8:
        rel = struct.unpack_from("<i", mv_t, i + 1)[0]
        if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == 0x0054B730:
            calls_54b730.append(t_va + i)
print(f"  calls to 0x0054B730: {[hex(x) for x in calls_54b730]}")
print(f"  refs to 0x029EF000: {[hex(x) for x in u32_text.get(0x029EF000, [])]}")

# 2. Check strings from 0x004087DC..0x00408866 (0x024FB560)
print("\n=== Strings in 0x004087A0 (0x024FB560 / 0x02501220) ===")
for va in [0x00C2AD50, 0x00C55694, 0x00C3D07C, 0x00BF3928, 0x00C5ED88, 0x00C2937C, 0x00C4638C]:
    print(f"  0x{va:08X}: {read_cstr(va)!r}")

# 3. Check what is at 0x024FB558..0x02502000 and 0x00D6FA00..0x00D70000 and 0x00D60000..
# Also check all refs to 0x02501220 and 0x024FB560
for va, nm in [(0x02501220, "0x02501220"), (0x024FB560, "0x024FB560"), (0x024FB558, "0x024FB558"),
               (0x0324A150, "0x0324A150"), (0x0324A154, "0x0324A154"), (0x0324A158, "0x0324A158"),
               (0x0324A558, "0x0324A558"), (0x0324A958, "0x0324A958"), (0x0324AD58, "0x0324AD58"),
               (0x0324D188, "0x0324D188"), (0x0324D990, "0x0324D990"), (0x0324D994, "0x0324D994")]:
    refs = u32_text.get(va, [])
    print(f"  {nm}: {len(refs)} refs -> {[hex(x) for x in refs[:10]]}")

# 4. Inspect Plutonium bootstrapper around 0x139971D0..0x13997500
BOOT = r"bin4047\plutonium-bootstrapper-win32.exe"
pe_b = pefile.PE(BOOT, fast_load=True)
ib_b = pe_b.OPTIONAL_HEADER.ImageBase
with open(BOOT, "rb") as f:
    bdata = f.read()

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
def bva2off(va): return pe_b.get_offset_from_rva(va - ib_b)

print("\n=== Plutonium 0x139971F0..0x139974B0 disasm ===")
# find function start before 0x13997211
boff = bva2off(0x139971E0)
for ins in md.disasm(bdata[boff:boff+0x2D0], 0x139971E0):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
    if ins.mnemonic == "ret" and ins.address > 0x13997430:
        break
