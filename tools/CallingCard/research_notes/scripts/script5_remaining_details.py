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
    drefs = sorted(set(idautils.DataRefsTo(fea)))
    p(f"\n==================== FUNC {fea:#x} ({name}) ====================")
    p(f"callers ({len(callers)}): {' '.join(hex(c) for c in callers[:40])}")
    if drefs:
        p(f"data refs ({len(drefs)}): {' '.join(hex(d) for d in drefs[:20])}")
    if f:
        strs = []
        for item_ea in idautils.FuncItems(f.start_ea):
            for dr in idautils.DataRefsFrom(item_ea):
                sval = idc.get_strlit_contents(dr, -1, 0)
                if sval:
                    try:
                        strs.append((item_ea, dr, sval.decode("latin1")))
                    except Exception:
                        pass
        if strs:
            p("strings:")
            for iea, dr, sv in strs[:25]:
                p(f"  {iea:#x}: {sv!r}")
    try:
        c = ida_hexrays.decompile(fea)
        txt = str(c)
        p(txt if len(txt) <= max_len else txt[:max_len] + "\n...TRUNC")
    except Exception as e:
        p(f"decompile failed: {e}")

p("=== 1. CALLING CARD UI / COMPOSITE EMBLEM / SNAPSHOT / CONNECT FUNCS ===")
funcs = [
    0x4c30f0, 0x987d60, 0x98a940, 0x98c380,
    0x51c980, 0x7e9070, 0x446460,
    0x670590, 0x47c120, 0x6543c0,
    0x5d2e90, 0x6d63f0, 0x552c10, 0x5a8530
]
for ea in funcs:
    dump_func(ea)

p("\n=== 2. GSC / CMD ENTRY FOR addtestclient AROUND 0xd6d4bc ===")
# Usually GSC function table has name, func, dev_only or 12 bytes/16 bytes per entry; let's inspect surrounding structs
for ea in range(0xd6d4b0, 0xd6d500, 4):
    val = ida_bytes.get_dword(ea)
    sv = idc.get_strlit_contents(val, -1, 0)
    p(f"  {ea:#x}: {val:#x} {repr(sv) if sv else ''}")
# Also search for xrefs to 0x5514b0 (SV_AddTestClient) or nearby
p("Xrefs to 0x5514b0:")
for x in idautils.XrefsTo(0x5514b0):
    f = ida_funcs.get_func(x.frm)
    p(f"  <- {x.frm:#x} in {f.start_ea:#x}" if f else f"  <- {x.frm:#x} (data)")
# Search data segment for pointer 0x5514b0
for seg_ea in idautils.Segments():
    seg_end = idc.get_segm_end(seg_ea)
    for addr in range(seg_ea, seg_end - 4, 4):
        if ida_bytes.get_dword(addr) == 0x5514b0:
            p(f"  raw dword ref to 0x5514b0 at {addr:#x}")
            for off in range(-8, 16, 4):
                v = ida_bytes.get_dword(addr + off)
                sv = idc.get_strlit_contents(v, -1, 0)
                p(f"    {addr+off:#x}: {v:#x} {repr(sv) if sv else ''}")

p("\n=== 3. SEARCH FOR ALL IMM REFERENCES TO 0x2F382B0..0x2F3E9A0 & 0x1020AF4..0x1020B08 ===")
# Scan all executable segments for 4-byte immediate values in type1 pool range or type1 table range
for seg_ea in idautils.Segments():
    seg_name = idc.get_segm_name(seg_ea)
    seg_end = idc.get_segm_end(seg_ea)
    if seg_name in (".text", ".rdata", ".data"):
        for addr in range(seg_ea, seg_end - 4):
            val = ida_bytes.get_dword(addr)
            if 0x2F382B0 <= val <= 0x2F3E9A0 or 0x1020AF4 <= val <= 0x1020B07:
                f = ida_funcs.get_func(addr)
                p(f"  [{seg_name}] {addr:#x} -> {val:#x} (in func {f.start_ea:#x})" if f else f"  [{seg_name}] {addr:#x} -> {val:#x} (data)")

p("\n=== 4. DISASM OF sub_6EB060 ===")
f = ida_funcs.get_func(0x6eb060)
for ea in idautils.FuncItems(f.start_ea):
    p(f"  {ea:#x}: {idc.generate_disasm_line(ea, 0)}")

p("\n=== 5. SEARCH FOR WRITERS TO CONFIGSTRING 342 / +342 ===")
for x in idautils.CodeRefsTo(0x454410, 0):
    f = ida_funcs.get_func(x)
    if f:
        # check nearby instructions for 342 or 0x156
        for iea in idautils.FuncItems(f.start_ea):
            dis = idc.generate_disasm_line(iea, 0)
            if "156h" in dis or "342" in dis:
                p(f"  {f.start_ea:#x} @ {iea:#x}: {dis}")

out.close()
idapro.close_database(False)
print("DONE script5")
