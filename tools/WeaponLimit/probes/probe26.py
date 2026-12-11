import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va): return pe.get_offset_from_rva(va - ib)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

for va in [0x004832A0, 0x004E3630, 0x0051BD70, 0x005D2F00, 0x005AD300, 0x0084E800, 0x00848AC0]:
    print(f"=== 0x{va:08X} ===")
    off = va2off(va)
    for idx, ins in enumerate(md.disasm(data[off:off+0x70], va)):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
        if ins.mnemonic == "ret" or idx > 30:
            break
