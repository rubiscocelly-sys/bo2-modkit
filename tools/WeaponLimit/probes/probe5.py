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

# 1. Check DB_FindXAssetHeader (0x6F9030) and DB_IsXAssetDefault (0x4F3F70) and DB_EnumXAssets (0x5EB580) calls for type 30 (0x1E), 31 (0x1F), 48 (0x30)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = True

def disasm_at(va, n=24):
    off = va2off(va)
    return list(md.disasm(data[off:off+n], va))

print("=== Check 0x00D60E0C table references ===")
# Find any ref to 0x00D60000..0x00D62000 in .text
for v in sorted(u32_text):
    if 0x00D60000 <= v <= 0x00D62000:
        print(f"  0x{v:08X} -> refs={[hex(x) for x in u32_text[v]]} | str@ptr={read_cstr(read_u32(v))!r}")

# Also inspect 0x00D60E0C - 0x00D60900..0x00D61200 to find start of table
for va in range(0x00D60D80, 0x00D60E30, 4):
    val = read_u32(va)
    print(f"  0x{va:08X}: 0x{val:08X} {read_cstr(val)!r}")

# 2. Check DB_XAssetPoolSizes / Ptrs around index 30 and 48 in DB_InitPools or g_assetNames
print("\n=== Check 0x00D4A8F0..0x00D4B500 layout ===")
for idx in [25, 29, 30, 31, 47, 48, 49]:
    nm = read_cstr(read_u32(0x00D4A8F0 + idx*4))
    sz = read_u32(0x00D4AFD0 + idx*4)
    pt = read_u32(0x00D4B390 + idx*4)
    print(f"  idx={idx:2d}: name={nm!r:20s} pool_size={sz:5d} pool_ptr=0x{pt:08X}")

# Wait! Why did pool[30] have size 2048 and pool[48] have size 1024? Check DB_GetXAssetTypeSize or pool init!
# Let's check all calls to 0x006F9030 (DB_FindXAssetHeader) and see what type arg is pushed before it
print("\n=== Calls to DB_FindXAssetHeader (0x006F9030) with push 0x1E (30), 0x1F (31), 0x30 (48) ===")
for i in range(0, len(mv_t) - 4):
    if mv_t[i] == 0xE8:
        rel = struct.unpack_from("<i", mv_t, i + 1)[0]
        target = (t_va + i + 5 + rel) & 0xFFFFFFFF
        if target == 0x006F9030:
            cva = t_va + i
            insns = disasm_at(cva - 20, 26)
            txt = " ; ".join(f"{ins.mnemonic} {ins.op_str}" for ins in insns)
            if any(x in txt for x in ("0x1e", "0x1f", "0x30", "0x19")):
                print(f"  0x{cva:08X}: {txt}")

# 3. Check 0x021EA230 surroundings and refs
print("\n=== .text refs around 0x021EA230 (0x021E9000..0x021EB000) ===")
for v in sorted(u32_text):
    if 0x021E9000 <= v <= 0x021EB000:
        print(f"  0x{v:08X}: {len(u32_text[v]):3d} refs -> {[hex(x) for x in u32_text[v][:8]]}")

# 4. Find Lua function registration for GetWeaponOptionImage by searching for 'GetWeaponOptionImage' string index or function table
# Wait: look at 0x00D60E0C - maybe 0x00D609F0 is start of array, and parallel array of function pointers is right after!
# Let's check 0x00D60900..0x00D61500 for non-string pointers (in .text 0x401000..0xB54240)
print("\n=== Scanning 0x00D60900..0x00D61600 for string/code table structure ===")
for va in range(0x00D60900, 0x00D61600, 4):
    val = read_u32(va)
    if 0x00401000 <= val <= 0x00B54240:
        print(f"  CODE PTR @ 0x{va:08X}: 0x{val:08X}")
        break
# Let's find first string and first code ptr around 0x00D60E0C
first_str = None
for va in range(0x00D60E0C, 0x00D60000, -4):
    if not read_cstr(read_u32(va)):
        first_str = va + 4
        break
last_str = None
for va in range(0x00D60E0C, 0x00D62000, 4):
    if not read_cstr(read_u32(va)):
        last_str = va
        break
if first_str and last_str:
    cnt = (last_str - first_str) // 4
    idx = (0x00D60E0C - first_str) // 4
    print(f"  String array: 0x{first_str:08X}..0x{last_str:08X} (count={cnt}), GetWeaponOptionImage idx={idx}")
    print(f"  Refs to first_str (0x{first_str:08X}): {[hex(x) for x in u32_text.get(first_str, [])]}")
    # check if code ptrs follow immediately at last_str
    print(f"  After last_str (0x{last_str:08X}): {[hex(read_u32(last_str + k*4)) for k in range(6)]}")
    if 0x00401000 <= read_u32(last_str) <= 0x00B54240:
        fn_addr = read_u32(last_str + idx * 4)
        print(f"  GetWeaponOptionImage func ptr = 0x{fn_addr:08X}")
        fn_name_addr = read_u32(last_str + (idx + 1) * 4)
        print(f"  GetWeaponOptionName  func ptr = 0x{fn_name_addr:08X}")

# 5. Inspect netfields around 0x005B7600 / strings like 'lerp.u.player.meleeWeaponCamo'
print("\n=== Netfield string refs in .rdata/.data ===")
for pat in [b"meleeWeaponCamo", b"stowedWeaponCamo", b"weaponOptions", b"offHandIndex", b"weaponTime", b"ps.weapon"]:
    pos = 0
    while True:
        idx = data.find(pat, pos)
        if idx == -1: break
        nul = data.rfind(b"\x00", max(0, idx-40), idx)
        ss = nul + 1 if nul != -1 else idx
        se = data.find(b"\x00", idx, idx+80)
        va = off2va(ss)
        s = data[ss:se]
        # search .rdata/.data for va
        refs = []
        for sname in (b".rdata", b".data"):
            sec = [sc for sc in pe.sections if sc.Name.startswith(sname)][0]
            so, ssz = sec.PointerToRawData, sec.SizeOfRawData
            sva = ib + sec.VirtualAddress
            mv = memoryview(data)[so:so+ssz]
            for j in range(0, len(mv)-3, 4):
                if struct.unpack_from("<I", mv, j)[0] == va:
                    refs.append(sva + j)
        print(f"  str@0x{va:08X} {s!r} -> data_refs={[hex(r) for r in refs]}")
        pos = idx + len(pat)
