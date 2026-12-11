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

def find_func_start(va):
    off = va2off(va)
    cur = off
    while cur > t_off + 2:
        if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
            return off2va(cur)
        cur -= 1
    return va - 0x80

# 1. Check Plutonium patch sites in t6mp.exe: 0x004AC699, 0x004AC6D8, 0x004EB242, 0x0047C6F6
print("=== Plutonium-patched sites in t6mp.exe ===")
for va in [0x004AC699, 0x004AC6D8, 0x004EB242, 0x0047C6F6]:
    fs = find_func_start(va)
    print(f"  patch@0x{va:08X} (func@0x{fs:08X}):")
    off = va2off(max(fs, va - 0x20))
    for ins in md.disasm(data[off:off+0x40], max(fs, va - 0x20)):
        mark = " <---" if ins.address <= va < ins.address + ins.size else ""
        print(f"    0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}{mark}")

# 2. Check string 0xbe586c (UIExpression table file) and callers of 0x005023A4, 0x00502579
print(f"\n=== 0x00BE586C = {read_cstr(0x00BE586C)!r} ===")
for va, desc in [(0x005023A4, "camo_ref"), (0x00502579, "camo_knife_ref"), (0x008223E4, "calcWeaponOptions"), (0x0082265B, "camo_lua_1"), (0x00825722, "camo_lua_2"), (0x0082AECF, "updateWeaponOptions")]:
    fs = find_func_start(va)
    print(f"  {desc}: xref=0x{va:08X}, func=0x{fs:08X}")

# 3. Search .text for ALL references to 0x00D4AFD0+i*4 or 0x00D4B390+i*4 (any direct pool slot reads)
print("\n=== Direct .text refs to any entry in 0xD4AFD0..0xD4B570 ===")
for v in sorted(u32_text):
    if 0x00D4AFD0 <= v < 0x00D4B570:
        print(f"  0x{v:08X}: {[hex(x) for x in u32_text[v]]}")

# 4. Find ALL static arrays in .data (0x00D42000..0x043A7C04) referenced by functions that call BG_GetWeaponVariantDef (0x5C35B0), BG_GetWeaponDef (0x5225F0), BG_GetNumWeapons (0x4707B0), CG_RegisterWeapon, G_RegisterWeapon!
# Specifically, let's collect all functions calling 0x004707B0 (BG_GetNumWeapons) and see what static arrays they index or what 0x100/0xFF/0x400 constants they use!
print("\n=== Callers of BG_GetNumWeapons (0x004707B0) and their static array/imm256 hits ===")
calls_numweap = []
for i in range(0, len(mv_t) - 4):
    if mv_t[i] == 0xE8:
        rel = struct.unpack_from("<i", mv_t, i + 1)[0]
        if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == 0x004707B0:
            calls_numweap.append(t_va + i)

for cva in calls_numweap:
    fs = find_func_start(cva)
    off = va2off(fs)
    arrs = []
    cmps = []
    for ins in md.disasm(data[off:off+0x300], fs):
        if ins.address > fs + 0x10 and data[va2off(ins.address)-1] == 0xCC and data[va2off(ins.address)-2] == 0xCC:
            break
        s = f"{ins.mnemonic} {ins.op_str}"
        if "0x100" in s or "0xff" in s or "0x400" in s or "0x3ff" in s:
            cmps.append(f"0x{ins.address:08X}:{s}")
        for m_off in range(len(ins.bytes)-3):
            v = struct.unpack_from("<I", ins.bytes, m_off)[0]
            if 0x00D42000 <= v <= 0x043A7C04 and ("*" in ins.op_str or "+" in ins.op_str):
                arrs.append(f"0x{ins.address:08X}:0x{v:08X}({s})")
    if arrs or cmps:
        print(f"  func@0x{fs:08X} (calls BG_GetNumWeapons@0x{cva:08X}):")
        for a in arrs[:6]: print(f"    arr: {a}")
        for c in cmps[:4]: print(f"    cmp: {c}")
