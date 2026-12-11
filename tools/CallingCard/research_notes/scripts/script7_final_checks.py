import sys, idapro

db_path = sys.argv[1]
out_path = sys.argv[2]

idapro.open_database(db_path, True)

import idaapi, idautils, ida_bytes, ida_hexrays, ida_funcs, ida_name, idc

ida_hexrays.init_hexrays_plugin()
out = open(out_path, "w", encoding="utf-8")

def p(*args):
    print(*args, file=out)

def dump_func(ea, max_len=10000):
    f = ida_funcs.get_func(ea)
    fea = f.start_ea if f else ea
    name = ida_name.get_name(fea)
    callers = sorted({
        ida_funcs.get_func(x).start_ea
        for x in idautils.CodeRefsTo(fea, 0)
        if ida_funcs.get_func(x)
    })
    p(f"\n==================== FUNC {fea:#x} ({name}) ====================")
    p(f"callers ({len(callers)}): {' '.join(hex(c) for c in callers[:30])}")
    try:
        c = ida_hexrays.decompile(fea)
        txt = str(c)
        p(txt if len(txt) <= max_len else txt[:max_len] + "\n...TRUNC")
    except Exception as e:
        p(f"decompile failed: {e}")

for ea in (0x44a630, 0x986780, 0x46df10, 0x618bb0, 0x6eaa00, 0x4b58d0, 0x491870):
    dump_func(ea)

p("\n=== DISASM OF sub_6B7C00 ===")
f = ida_funcs.get_func(0x6b7c00)
for ea in idautils.FuncItems(f.start_ea):
    p(f"  {ea:#x}: {idc.generate_disasm_line(ea, 0)}")

p("\n=== DISASM OF 0x91ab30, 0x91ab50, 0x91aee0 ===")
for start in (0x91ab30, 0x91ab50, 0x91aee0):
    p(f"-- {start:#x} --")
    for ea in range(start, start + 0x40):
        if idc.get_item_head(ea) == ea:
            dis = idc.generate_disasm_line(ea, 0)
            p(f"  {ea:#x}: {dis}")
            if "retn" in dis or "jmp" in dis:
                break

p("\n=== CALLERS OF sub_6EAA00 WITH ~342 OR 86 ===")
for x in idautils.CodeRefsTo(0x6eaa00, 0):
    f = ida_funcs.get_func(x)
    p(f"  0x6eaa00 <- {x:#x} in {f.start_ea if f else 0:#x}")

p("\n=== CONTEXT AROUND 0x7f0e98 AND 0x87725c ===")
for addr in (0x7f0e98, 0x87725c, 0x8772fa):
    p(f"-- around {addr:#x} --")
    for ea in range(addr - 0x40, addr + 0x20):
        if idc.get_item_head(ea) == ea:
            p(f"  {ea:#x}: {idc.generate_disasm_line(ea, 0)}")

out.close()
idapro.close_database(False)
print("DONE script7")
