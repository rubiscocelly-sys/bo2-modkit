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

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

print("=== Disasm 0x00502300..0x005023D0 (weaponoptions.csv loader!) ===")
off = va2off(0x00502300)
for ins in md.disasm(data[off:off+0xD0], 0x00502300):
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")

print("\n=== Disasm 0x00495950..0x00495B00 (Lua UIExpression C-function reg!) ===")
off = va2off(0x00495950)
for ins in md.disasm(data[off:off+0x1B0], 0x00495950):
    s = ""
    if ins.mnemonic == "push" and ins.op_str.startswith("0x"):
        try:
            v = int(ins.op_str, 16)
            cs = read_cstr(v)
            if cs: s = f" ; {cs!r}"
        except Exception:
            pass
    print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}{s}")

# Also search for ALL Lua C-functions named GetWeaponOptionImage / GetWeaponOptionName in 0x00494D50..0x00496500
print("\n=== Searching 'WeaponOption' pushes in 0x00494D50..0x00496800 ===")
off = va2off(0x00494D50)
insns = list(md.disasm(data[off:off+0x1800], 0x00494D50))
for i, ins in enumerate(insns):
    if ins.mnemonic == "push" and ins.op_str.startswith("0x"):
        try:
            v = int(ins.op_str, 16)
            cs = read_cstr(v)
            if cs and ("WeaponOption" in cs or "Attachment" in cs or "Weapon" in cs or "Camo" in cs):
                nxt = insns[i+1] if i+1 < len(insns) else None
                nxt2 = insns[i+2] if i+2 < len(insns) else None
                print(f"  0x{ins.address:08X}: {cs!r:35s} | next: {nxt.mnemonic if nxt else ''} {nxt.op_str if nxt else ''} | {nxt2.mnemonic if nxt2 else ''} {nxt2.op_str if nxt2 else ''}")
        except Exception:
            pass
