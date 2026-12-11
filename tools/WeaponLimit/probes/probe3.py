import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va):
    return pe.get_offset_from_rva(va - ib)

def off2va(off):
    return ib + pe.get_rva_from_offset(off)

def read_u32(va):
    return struct.unpack_from("<I", data, va2off(va))[0]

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

u32_text = {}
mv_t = memoryview(data)[t_off:t_end]
for i in range(0, len(mv_t) - 3):
    v = struct.unpack_from("<I", mv_t, i)[0]
    u32_text.setdefault(v, []).append(t_va + i)

# 1. Inspect data_refs from probe2: 0x104e240, 0xd4a968, 0xd60e0c
print("=== Inspecting data_refs from probe2 ===")
for addr, desc in [(0x0104E240, "attachmentUnique"), (0x00D4A968, "attachmentunique"), (0x00D60E0C, "GetWeaponOptionImage")]:
    print(f"\n[{desc}] @ 0x{addr:08X}:")
    for off in range(-0x20, 0x30, 4):
        va = addr + off
        val = read_u32(va)
        s = read_cstr(val)
        refs = u32_text.get(va, [])
        print(f"  0x{va:08X}: 0x{val:08X} {repr(s) if s else ''} (text_refs={[hex(x) for x in refs[:5]]})")

# 2. Check all Lua functions around GetWeaponOptionImage (0x00D60E0C)
print("\n=== Lua Weapon/Option functions around 0x00D60E0C ===")
for va in range(0x00D60D00, 0x00D61000, 8):
    nptr = read_u32(va)
    fptr = read_u32(va + 4)
    s = read_cstr(nptr)
    if s:
        print(f"  0x{va:08X}: {s:32s} -> 0x{fptr:08X}")

# 3. Check asset type names table around 0x00D4A968
print("\n=== Asset type names table around 0x00D4A968 ===")
# pool[48] is attachmentunique, so 0x00D4A968 - 48*4 = 0x00D4A8A8!
base_names = 0x00D4A968 - 48 * 4
for i in range(60):
    nptr = read_u32(base_names + i * 4)
    s = read_cstr(nptr)
    sz = read_u32(0xD4AFD0 + i * 4)
    pt = read_u32(0xD4B390 + i * 4)
    print(f"  type[{i:2d}] {str(s):24s} size={sz:6d} (0x{sz:04X}) ptr=0x{pt:08X}")

# 4. Scan .text for ALL references in [0x0324B000 .. 0x03256000] (region around 0x0324CD88)
print("\n=== .text references to 0x0324A000..0x03258000 ===")
hits = {}
for i in range(0, len(mv_t) - 3):
    v = struct.unpack_from("<I", mv_t, i)[0]
    if 0x0324A000 <= v <= 0x03258000:
        hits.setdefault(v, []).append(t_va + i)
for v in sorted(hits):
    print(f"  0x{v:08X}: {len(hits[v]):3d} refs -> {[hex(x) for x in hits[v][:8]]}")
