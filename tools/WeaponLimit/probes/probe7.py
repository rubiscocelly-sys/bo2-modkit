import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va): return pe.get_offset_from_rva(va - ib)
def off2va(off): return ib + pe.get_rva_from_offset(off)
def read_u32(va): return struct.unpack_from("<I", data, va2off(va))[0]
def read_i32(va): return struct.unpack_from("<i", data, va2off(va))[0]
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

# 1. GetWeaponOptionImage enum ID from 0x00D611C8 + 207*4
id_get_weap_opt_img = read_u32(0x00D611C8 + 207 * 4)
id_get_weap_opt_name = read_u32(0x00D611C8 + 208 * 4)
print(f"=== UIExpression IDs ===")
print(f"  GetWeaponOptionImage (idx 207): id = {id_get_weap_opt_img} (0x{id_get_weap_opt_img:X})")
print(f"  GetWeaponOptionName  (idx 208): id = {id_get_weap_opt_name} (0x{id_get_weap_opt_name:X})")
for k in range(200, 215):
    nm = read_cstr(read_u32(0x00D60AD0 + k * 4))
    eid = read_u32(0x00D611C8 + k * 4)
    print(f"    [{k}] {str(nm):32s} -> id={eid} (0x{eid:X})")

# Find callers of 0x008B3640 or refs to 0x00D611C8
print(f"  refs to 0x00D611C8: {[hex(x) for x in u32_text.get(0x00D611C8, [])]}")
calls_8b3640 = []
for i in range(0, len(mv_t) - 4):
    if mv_t[i] == 0xE8:
        rel = struct.unpack_from("<i", mv_t, i + 1)[0]
        if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == 0x008B3640:
            calls_8b3640.append(t_va + i)
print(f"  calls to 0x008B3640: {[hex(x) for x in calls_8b3640]}")

# Also search for references to id_get_weap_opt_img (e.g. cmp eax, id) or switch table containing UIExpression handlers!
# Let's check all refs to 0x0047E790 callers
calls_47e790 = []
for i in range(0, len(mv_t) - 4):
    if mv_t[i] == 0xE8:
        rel = struct.unpack_from("<i", mv_t, i + 1)[0]
        if ((t_va + i + 5 + rel) & 0xFFFFFFFF) == 0x0047E790:
            calls_47e790.append(t_va + i)
print(f"  calls to 0x0047E790: {[hex(x) for x in calls_47e790]}")

# Find where GetWeaponOptionImage is dispatched (search for 0x00C61000.. or search for `0x495977` / `0x4959d4` function!)
# Wait: earlier we saw GetNumWeaponOptions @ 0x4959D4 and GetWeaponOptionLocked @ 0x495977! Let's check what function is around 0x495900!
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
print("\n=== Searching UIExpression switch / handler around 0x00495800..0x00496000 or imm = id_get_weap_opt_img ===")
for v in [id_get_weap_opt_img, id_get_weap_opt_img + 0x18]:
    print(f"  exact u32 0x{v:X} in .text: {[hex(x) for x in u32_text.get(v, [])[:20]]}")

# 2. Check Plutonium bootstrapper references to dat_129b6760, dat_129b6764, dat_129b67ac, dat_129b67a8
BOOT = r"bin4047\plutonium-bootstrapper-win32.exe"
pe_b = pefile.PE(BOOT, fast_load=True)
ib_b = pe_b.OPTIONAL_HEADER.ImageBase
with open(BOOT, "rb") as f:
    bdata = f.read()

print("\n=== Plutonium refs to cached T6 pool pointers (0x129B6760..0x129B67B0) ===")
main_sec = [s for s in pe_b.sections if s.Name.startswith(b".main")][0]
m_off, m_sz = main_sec.PointerToRawData, main_sec.SizeOfRawData
m_va = ib_b + main_sec.VirtualAddress
for gva, gname in [
    (0x129B6760, "g_poolPtrs (0xD4B390)"),
    (0x129B6764, "g_poolSizes (0xD4AFD0)"),
    (0x129B6768, "g_poolEntrySizes? (0xD4B570)"),
    (0x129B67A8, "g_bg_lastParsedWeaponIndex (0x324D990)"),
    (0x129B67AC, "g_bg_weaponVariantDefs (0x324CD88)"),
]:
    pat = struct.pack("<I", gva)
    pos = 0
    hits = []
    while True:
        idx = bdata.find(pat, m_off + pos, m_off + m_sz)
        if idx == -1: break
        hits.append(m_va + (idx - m_off))
        pos = (idx - m_off) + 1
    print(f"  {gname:42s} @ 0x{gva:08X}: {len(hits)} hits -> {[hex(x) for x in hits]}")

# 3. Also search Plutonium .main for constants 0x1E (30), 0x30 (48), 0x19 (25), 0x400, 0x800, 0x100 around pool patching!
# Let's check all netfield tables in t6mp.exe!
# Remember from probe6: 0x00D56400 had 'lerp.u.player.stowedWeaponCamo' (stride 0x14 = 20 bytes!)
# Let's find the start & end of each 20-byte-stride netfield table around 0x00D55000..0x00D5E500!
print("\n=== Netfield tables (stride 0x14 = 20 bytes) ===")
def dump_netfields_containing(sample_va, label):
    # walk backwards by 0x14 while first dword is valid string
    cur = sample_va
    while read_cstr(read_u32(cur - 0x14)):
        cur -= 0x14
    start = cur
    entries = []
    while read_cstr(read_u32(cur)):
        name = read_cstr(read_u32(cur))
        off_val = read_u32(cur + 4)
        sz = read_u32(cur + 8)
        bits = read_i32(cur + 12)
        f16 = read_u32(cur + 16)
        entries.append((name, off_val, sz, bits, f16))
        cur += 0x14
    refs = u32_text.get(start, [])
    print(f"\n[{label}] start=0x{start:08X}, count={len(entries)}, refs={[hex(x) for x in refs]}")
    for i, (nm, ov, sz, bits, f16) in enumerate(entries):
        if any(k in nm.lower() for k in ("weap", "camo", "option", "offhand", "attach", "perk", "grenade", "melee", "ammo", "clip", "dual", "stowed")):
            print(f"  [{i:3d}] {nm:38s} off=0x{ov:04X} size={sz} bits={bits:4d} (0x{bits&0xFFFFFFFF:X}) f16={f16}")

for sva, lbl in [
    (0x00D557A4, "Table_1"),
    (0x00D56400, "Table_2"),
    (0x00D58664, "Table_3"),
    (0x00D5A0E0, "Table_4"),
    (0x00D5DB18, "Table_5"),
]:
    dump_netfields_containing(sva, lbl)
