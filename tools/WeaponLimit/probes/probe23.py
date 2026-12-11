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

# 1. Check exact layout of 0x0324A150..0x0324DA00 and every ref in .text
print("=== Exact variable map 0x0324A150..0x0324DA00 ===")
region_vars = sorted(v for v in u32_text if 0x0324A150 <= v <= 0x0324DA00)
for v in region_vars:
    refs = u32_text[v]
    print(f"  0x{v:08X} ({len(refs):2d} refs): {[hex(x) for x in refs[:6]]}")

# 2. Check ALL weapon-indexed arrays in .data across the entire binary:
# Check references to 0x0113F208, 0x010A7E28, 0x021EA230, 0x029862A0, 0x0323ED90, 0x0324A158, 0x0324A558, 0x0324A958, 0x0324CD88, 0x0324D188, 0x0324EEB8
# Plus check 0x02E1A180 & 0x02E1A280 (from 0x005B7F10)
print("\n=== Check 0x02E1A180 and 0x02E1A280 ===")
for va in [0x02E1A180, 0x02E1A280]:
    refs = u32_text.get(va, [])
    print(f"  0x{va:08X}: {len(refs)} refs")
    for r in refs[:5]:
        off = va2off(r - 10)
        print("    " + " | ".join(f"0x{i.address:08X}: {i.mnemonic} {i.op_str}" for i in md.disasm(data[off:off+24], r-10) if r-6 <= i.address <= r+6))

# 3. Check ALL `cmp reg, 0x100` / `cmp reg, 0xff` / `cmp reg, 0x400` / `cmp reg, 0x800` in weapon/attachment funcs
# Let's specifically check if there are any 1024 (0x400) or 2048 (0x800) arrays or bounds checks in attachment/statstable/weapon loading!
print("\n=== Check statstable / unlockables loader (0x005DE4A0 / 0x00467200..0x00467600 / 0x00590A80) ===")
for va in [0x00590A80, 0x00467230]:
    off = va2off(va)
    print(f"  --- 0x{va:08X} ---")
    for idx, ins in enumerate(md.disasm(data[off:off+0x120], va)):
        s = f"{ins.mnemonic} {ins.op_str}"
        if "0x" in s:
            print(f"    0x{ins.address:08X}: {s}")
        if idx > 60: break

# 4. Check what `0x00405F40` and `0x0068DDE0` (used on Weapon struct in `BG_GetWeaponName` etc.) do!
for va in [0x00405F40, 0x0068DDE0, 0x0056B9B0]:
    print(f"\n--- 0x{va:08X} ---")
    off = va2off(va)
    for idx, ins in enumerate(md.disasm(data[off:off+0xC0], va)):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
        if ins.mnemonic == "ret" or idx > 45:
            break
