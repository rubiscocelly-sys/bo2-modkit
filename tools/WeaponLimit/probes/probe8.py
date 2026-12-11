import struct, pefile, capstone

EXE = r"games\t6mp.exe"
pe = pefile.PE(EXE, fast_load=True)
ib = pe.OPTIONAL_HEADER.ImageBase
with open(EXE, "rb") as f:
    data = f.read()

def va2off(va): return pe.get_offset_from_rva(va - ib)
def off2va(off): return ib + pe.get_rva_from_offset(off)

text_sec = [s for s in pe.sections if s.Name.startswith(b".text")][0]
t_off, t_end = text_sec.PointerToRawData, text_sec.PointerToRawData + text_sec.SizeOfRawData
t_va = ib + text_sec.VirtualAddress

def find_func_start(va):
    off = va2off(va)
    cur = off
    while cur > t_off + 2:
        if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
            return off2va(cur)
        cur -= 1
    return va - 0x80

md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
for label, va in [
    ("GetWeaponOptionLocked_ref", 0x00495977),
    ("UIExpression_init_ref", 0x0054B769),
    ("UIExpression_eval_ref", 0x005AB066),
    ("Netfield_init_1", 0x0040805B),
    ("Netfield_init_2", 0x0040811B),
    ("Netfield_init_3", 0x0040859B),
    ("Netfield_init_4", 0x004087D3),
]:
    fs = find_func_start(va)
    print(f"=== {label}: xref=0x{va:08X}, func_start=0x{fs:08X} ===")
    off = va2off(fs)
    for idx, ins in enumerate(md.disasm(data[off:off+0x180], fs)):
        print(f"  0x{ins.address:08X}: {ins.mnemonic:7s} {ins.op_str}")
        if idx > 75:
            break
