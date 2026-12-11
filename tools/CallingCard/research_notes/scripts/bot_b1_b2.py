import os
import sys
import idapro

db_path = sys.argv[1]
out_path = sys.argv[2]
idapro.open_database(db_path, True)

import ida_bytes
import ida_funcs
import ida_hexrays
import idautils
import idc

ida_hexrays.init_hexrays_plugin()

out = open(out_path, "w", encoding="utf-8")


def p(*args):
    print(*args, file=out)


def dump_disasm(start_ea, end_ea, title):
    p(f"\n=== DISASM {title} ({start_ea:#x}..{end_ea:#x}) ===")
    ea = start_ea
    while ea < end_ea:
        insn_len = idc.get_item_size(ea)
        raw = ida_bytes.get_bytes(ea, insn_len)
        hex_b = " ".join(f"{b:02x}" for b in raw) if raw else ""
        dis = idc.generate_disasm_line(ea, 0)
        p(f"{ea:#08x}  {hex_b:<24}  {dis}")
        ea += insn_len if insn_len > 0 else 1


def dump_decomp(ea, title):
    p(f"\n=== DECOMP {title} ({ea:#x}) ===")
    f = ida_funcs.get_func(ea)
    fea = f.start_ea if f else ea
    try:
        p(str(ida_hexrays.decompile(fea)))
    except Exception as e:
        p(f"decomp fail: {e}")


dump_decomp(0x5BF5C0, "sub_5BF5C0")
dump_disasm(0x5BF6A0, 0x5BF7A0, "sub_5BF5C0 bot branch")
dump_decomp(0x5C08B0, "sub_5C08B0")
dump_disasm(0x5C08B0, 0x5C08F0, "sub_5C08B0")
dump_decomp(0x6AE180, "sub_6AE180")
dump_disasm(0x6AE180, 0x6AE1F0, "sub_6AE180")

# Check xrefs to dword_322C298 or whatever sub_5C08B0 reads
f_5c08b0 = ida_funcs.get_func(0x5C08B0)
if f_5c08b0:
    callers = sorted({ida_funcs.get_func(x).start_ea for x in idautils.CodeRefsTo(f_5c08b0.start_ea, 0) if ida_funcs.get_func(x)})
    p(f"\nsub_5C08B0 callers ({len(callers)}): " + " ".join(hex(c) for c in callers))

out.close()
idapro.close_database(False)
