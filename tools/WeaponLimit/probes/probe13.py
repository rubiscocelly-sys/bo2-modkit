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

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

def find_calls(target_va):
    res = []
    for i in range(0, len(mv_t) - 4):
        if mv_t[i] == 0xE8:
            rel = struct.unpack_from("<i", mv_t, i + 1)[0]
            if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == target_va:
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

print("=== Callers of 0x00502340 (weaponoptions.csv loader, size 0x1208) ===")
for cva in find_calls(0x00502340):
    print(f"  call@0x{cva:08X}:")
    off = va2off(cva - 24)
    for ins in md.disasm(data[off:off+32], cva - 24):
        print(f"    0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")

print("\n=== Callers of 0x00468020 (from jmp at 0x00502330) ===")
for cva in find_calls(0x00468020):
    print(f"  call@0x{cva:08X} (func@0x{find_func_start(cva):08X})")

# Also check refs to 0x021EA230 + 0x400 = 0x021EA630, and what is around 0x021EA230..0x021EC000
# And check refs to 0x0324AD58..0x0324B800, 0x0324D188..0x0324FA00, 0x029862A0..0x02988000, 0x0113F208..0x01141000
print("\n=== Checking neighbors of known weapon arrays in .data ===")
for start_va, end_va, label in [
    (0x0113F200, 0x01141000, "around 0x0113F208"),
    (0x021EA200, 0x021EC000, "around 0x021EA230"),
    (0x02986280, 0x02987500, "around 0x029862A0"),
    (0x03249000, 0x0324B800, "around 0x0324A158/A558/A958"),
    (0x0324CD80, 0x0324E000, "around 0x0324CD88/D188"),
]:
    print(f"\n--- {label} ---")
    for v in sorted(u32_text):
        if start_va <= v <= end_va:
            print(f"  0x{v:08X}: {len(u32_text[v]):3d} refs -> {[hex(x) for x in u32_text[v][:5]]}")

# Also search for ALL UIExpression evaluators! Check what references 0x005AAFD0 or 0x00D60AD0 or 0x029EF000 or 'GetWeaponOptionImage'
# Wait: earlier we saw 0x00D60E0C ('GetWeaponOptionImage') is entry 207 of 0x00D60AD0.
# When a menu calls UIExpression, how does UI evaluate an expression opcode > 0x18?
# Let's find all callers of 0x005AAFD0 and 0x005FABF0, or search for `0xcf` (207) / `0xe7` (207+24=231)!
print("\n=== Searching callers of 0x005AAFD0 (UIExpression compiler) & 0x0047E790 ===")
for fva, nm in [(0x005AAFD0, "UIExpression_compile"), (0x005FABF0, "UIExpression_link"), (0x0047E790, "UIExpression_get_id")]:
    cs = find_calls(fva)
    print(f"  {nm} (0x{fva:08X}): {[hex(x) for x in cs]}")
