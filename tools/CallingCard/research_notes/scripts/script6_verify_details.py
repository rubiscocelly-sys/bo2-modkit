import sys, idapro

db_path = sys.argv[1]
out_path = sys.argv[2]

idapro.open_database(db_path, True)

import idaapi, idautils, ida_bytes, ida_hexrays, ida_funcs, ida_name, idc

ida_hexrays.init_hexrays_plugin()
out = open(out_path, "w", encoding="utf-8")

def p(*args):
    print(*args, file=out)

def dump_func(ea, max_len=14000):
    f = ida_funcs.get_func(ea)
    fea = f.start_ea if f else ea
    name = ida_name.get_name(fea)
    callers = sorted({
        ida_funcs.get_func(x).start_ea
        for x in idautils.CodeRefsTo(fea, 0)
        if ida_funcs.get_func(x)
    })
    p(f"\n==================== FUNC {fea:#x} ({name}) ====================")
    p(f"callers ({len(callers)}): {' '.join(hex(c) for c in callers[:40])}")
    try:
        c = ida_hexrays.decompile(fea)
        txt = str(c)
        p(txt if len(txt) <= max_len else txt[:max_len] + "\n...TRUNC")
    except Exception as e:
        p(f"decompile failed: {e}")

p("=== 1. VERIFY 19 IMM HITS IN 0x2F382B0..0x2F3E9A0 ===")
hits = [
    0x44ebc4, 0x45c74c, 0x47a573, 0x4a430f, 0x4b0267, 0x514663, 0x56df4b,
    0x640f17, 0x6b7c24, 0x6b7c54, 0x6b7c6f, 0x6b7c9f, 0x6c45a9, 0x717ce7,
    0x7746f7, 0x774857, 0x95eca7, 0xa855d1, 0xac5832
]
for h in hits:
    head = idc.get_item_head(h)
    dis = idc.generate_disasm_line(head, 0)
    f = ida_funcs.get_func(head)
    p(f"  {h:#x} (head={head:#x}, func={f.start_ea if f else 0:#x}): {dis}")

p("\n=== 2. BOT XUID / CONNECT / CONFIGSTRING 342 WRITERS ===")
funcs = [
    0x401600, 0x4ed6a0, 0x4c8ef0, 0x650fc0, 0x6acdc0, 0x4ca7a0, 0x53d1c0,
    0x50d860, 0x59a570, 0x57f150, 0x66a9c0, 0x57ec40,
    0x988f00, 0x4b58d0, 0x4a9350, 0x528bc0
]
for ea in funcs:
    dump_func(ea)

p("\n=== 3. CHECK 0x854290 TABLE ENTRY FOR SV_AddTestClient ===")
for off in range(-12, 24, 4):
    v = ida_bytes.get_dword(0x854290 + off)
    sv = idc.get_strlit_contents(v, -1, 0)
    p(f"  {0x854290+off:#x}: {v:#x} {repr(sv) if sv else ida_name.get_name(v)}")

p("\n=== 4. DISASM AROUND 0x91a9a0 (uploadprofile) ===")
for ea in range(0x91a9a0, 0x91a9d0):
    if idc.get_item_head(ea) == ea:
        p(f"  {ea:#x}: {idc.generate_disasm_line(ea, 0)}")

p("\n=== 5. ALL XREFS TO sub_5DEE50, sub_696170, sub_4B69C0, sub_585EB0 ===")
for fea in (0x5dee50, 0x696170, 0x4b69c0, 0x585eb0):
    p(f"Refs to {fea:#x}:")
    for x in idautils.CodeRefsTo(fea, 0):
        f = ida_funcs.get_func(x)
        p(f"  <- {x:#x} in {f.start_ea if f else 0:#x}")

p("\n=== 6. CHECK ALL CALLERS OF sub_425E80 THAT PASS TYPE=1 OR VARIABLE ===")
# Let's check disassembly of call sites to sub_425E80
for x in idautils.CodeRefsTo(0x425e80, 0):
    f = ida_funcs.get_func(x)
    # print 4 instructions before x
    eas = []
    cur = idc.prev_head(x)
    for _ in range(5):
        eas.append(cur)
        cur = idc.prev_head(cur)
    p(f"Call sub_425E80 at {x:#x} (func {f.start_ea if f else 0:#x}):")
    for iea in reversed(eas):
        p(f"    {iea:#x}: {idc.generate_disasm_line(iea, 0)}")
    p(f"    {x:#x}: {idc.generate_disasm_line(x, 0)}")

out.close()
idapro.close_database(False)
print("DONE script6")
