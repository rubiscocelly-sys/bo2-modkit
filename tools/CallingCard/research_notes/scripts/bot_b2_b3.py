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


def dump_decomp(ea, title, limit=8000):
    p(f"\n=== DECOMP {title} ({ea:#x}) ===")
    f = ida_funcs.get_func(ea)
    fea = f.start_ea if f else ea
    callers = sorted({ida_funcs.get_func(x).start_ea for x in idautils.CodeRefsTo(fea, 0) if ida_funcs.get_func(x)})
    p(f"callers ({len(callers)}): " + " ".join(hex(c) for c in callers[:30]))
    try:
        txt = str(ida_hexrays.decompile(fea))
        p(txt if len(txt) < limit else txt[:limit] + "\n...TRUNC")
    except Exception as e:
        p(f"decomp fail: {e}")


# 1. Verify end of sub_5BF5C0 for live registers after 0x5bf71f
dump_disasm(0x5BF8C0, 0x5BF955, "sub_5BF5C0 tail")

# 2. Other caller of sub_5C08B0 and refs to dword_322C298
dump_decomp(0x8B5E70, "sub_8B5E70 (caller of sub_5C08B0)")

p("\n=== XREFS to dword_322C298 (0x322c298) ===")
for ref in idautils.DataRefsTo(0x322C298):
    f = ida_funcs.get_func(ref)
    fname = hex(f.start_ea) if f else "no_func"
    p(f"  {ref:#08x} in {fname}: {idc.generate_disasm_line(ref, 0)}")

# Also scan .text for immediate 0xE4AC (58540) to see where +0xE4AC is accessed
p("\n=== Search 0xE4AC in .text ===")
ea = 0x401000
while ea < 0xA80000:
    ea = ida_bytes.find_bytes("ac e4 00 00", ea, range_end=0xA80000)
    if ea == idc.BADADDR:
        break
    f = ida_funcs.get_func(ea)
    fname = hex(f.start_ea) if f else "no_func"
    item_ea = idc.get_item_head(ea)
    p(f"  {item_ea:#08x} (match {ea:#08x}) in {fname}: {idc.generate_disasm_line(item_ea, 0)}")
    ea += 4

# 3. All callers of sub_6AE180
p("\n=== ALL CALLERS OF sub_6AE180 (0x6ae180) ===")
callers_6ae180 = sorted({ida_funcs.get_func(x).start_ea for x in idautils.CodeRefsTo(0x6AE180, 0) if ida_funcs.get_func(x)})
p("callers: " + " ".join(hex(c) for c in callers_6ae180))
for c in callers_6ae180:
    if c != 0x5BF5C0:
        dump_decomp(c, f"caller_of_6AE180_{c:#x}")

# 4. sub_696170 and its callers
dump_decomp(0x696170, "sub_696170")

out.close()
idapro.close_database(False)
