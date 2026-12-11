"""Patch omnimovement.dll (j@leetinservers) so sideways sprint is full speed.

Findings (t6mp.exe, by disassembly):
 1) PM_GroundMove 0x9475a0: when sprinting, rightmove *= GetSprintStrafeScale();
    0x665940 is `fld [0xc22528]` = hard-coded 0.667f (dvar NOT used).
 2) Speed scale fn 0x943fb0: back term *= dvar player_backSpeedScale (0x944002),
    right term *= dvar player_strafeSpeedScale (0x94403b) -> 0.7 / 0.8. The
    plugin's dvar write apparently doesn't take effect, so patch the code:
    `mov eax,[dvar]; push eax; call getfloat` (11 bytes) -> `fld1; push eax; nop*8`.
Fix = cave at RVA 0x3880 run at the end of the plugin's dvar callback:
 write 1.0f to 0xc22528, then VirtualProtect + patch both sites (+restore).
Position independent. Usage: python patch_omnimovement.py <pristine.dll> <out.dll>"""
import struct, sys, pefile
src, out = sys.argv[1], sys.argv[2]
d = bytearray(open(src, "rb").read())
P = 0xb27
assert d[P:P+20].hex() == "5e85c0740ec740180000b443c7401c0000b443c3", "unexpected build"
disp = 0x4010 - 0x3897
def site(a):  # write d9 e8 50 + 8 nops at VA a (11 bytes)
    return (bytes.fromhex("c705") + struct.pack("<I", a)   + bytes.fromhex("d9e85090") +
            bytes.fromhex("c705") + struct.pack("<I", a+4) + bytes.fromhex("90909090") +
            bytes.fromhex("66c705") + struct.pack("<I", a+8) + bytes.fromhex("9090") +
            bytes.fromhex("c605") + struct.pack("<I", a+10) + bytes.fromhex("90"))
def vp(addr, size, prot_hex):  # eax = &old on stack top; stdcall VirtualProtect via [esi]
    return (bytes.fromhex("89e050") + bytes.fromhex(prot_hex) + bytes.fromhex("6a%02x" % size)
            + b"\x68" + struct.pack("<I", addr) + bytes.fromhex("ff16"))
cave  = bytes.fromhex("85c0740e" "c740180000b443" "c7401c0000b443")
cave += bytes.fromhex("e800000000" "59" "8db1") + struct.pack("<i", disp)   # esi = &IAT[VirtualProtect]
cave += bytes.fromhex("83ec04")
cave += vp(0xc22528, 4, "6a04")                                  # RW
cave += bytes.fromhex("c705") + struct.pack("<I", 0xc22528) + struct.pack("<f", 1.0)
cave += vp(0x944002, 0x44, "6a40")                               # RWX
cave += site(0x944002) + site(0x94403b)
cave += bytes.fromhex("8b0424" "83ec04" "89e1" "51" "50" "6a44") + b"\x68" + struct.pack("<I", 0x944002) + bytes.fromhex("ff16" "83c404")
cave += bytes.fromhex("83c404" "5e" "c3")
assert len(cave) < 0x170, len(cave)
coff = 0x400 + 0x2880
assert d[coff:coff+len(cave)] == b"\x00" * len(cave)
d[coff:coff+len(cave)] = cave
d[P:P+20] = b"\xe9" + struct.pack("<i", 0x3880 - (0x1727 + 5)) + b"\x90" * 15
s = pefile.PE(data=bytes(d)).sections[0]
struct.pack_into("<I", d, s.get_file_offset() + 8, 0x2a00)
open(out, "wb").write(d); print("ok", out, len(cave))
