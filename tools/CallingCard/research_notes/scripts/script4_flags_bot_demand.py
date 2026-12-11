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

p("=== 1. FETCH / UNPACK / TICK / CALLBACK FUNCS ===")
funcs = [
    0x684670, 0x6e6500, 0x6f0fd0, 0x4fc4e0,
    0x91ad40, 0x91aee0, 0x91ab30, 0x91ab50,
    0x5bc0c0, 0x4b8ed0, 0x7e7020,
    0x6d6cc0, 0x670420, 0x6545c0,
    0x5514b0, 0x679b50,
    0x58acb0, 0x4f76e0,
    0x6b7c00
]
for ea in funcs:
    dump_func(ea)

p("\n=== 2. XREFS TO addtestclient (0xd6d4bc) & Bot funcs ===")
for ea in (0xd6d4bc, 0xc57254, 0xc5a16c, 0xd6f6f0, 0x11ab4c8, 0x11a9e58):
    p(f"Xrefs to {ea:#x}:")
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        p(f"  <- {x.frm:#x} in {f.start_ea:#x}" if f else f"  <- {x.frm:#x} (data)")
    # if table entry around 0xd6d4bc
    if ea == 0xd6d4bc:
        for off in range(-8, 24, 4):
            val = ida_bytes.get_dword(ea + off)
            p(f"  {ea+off:#x}: {val:#x} ({ida_name.get_name(val)})")

p("\n=== 3. XREFS TO OTHER CACHE POOLS FOR COMPARISON ===")
for name, start, end in [
    ("type0_pool", 0x2F43C20, 0x2F43C20 + 64*0x420),
    ("type2_pool", 0x2F33E08, 0x2F33E08 + 12*0x5B8),
    ("type3_pool", 0x2F54428, 0x2F54428 + 64*0x50),
    ("type4_pool", 0x2F3E9A0, 0x2F3E9A0 + 16*0x468),
]:
    p(f"{name} ({start:#x}..{end:#x}):")
    for ea in range(start, end):
        for x in idautils.XrefsTo(ea):
            f = ida_funcs.get_func(x.frm)
            p(f"  {ea:#x} <- {x.frm:#x} in {f.start_ea:#x}" if f else f"  {ea:#x} <- {x.frm:#x} (data)")

p("\n=== 4. UI / CALLING CARD XREFS (0x98bf60, 0x8bece0) ===")
for ea in (0x98bf60, 0x8bece0):
    p(f"Xrefs to {ea:#x}:")
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        p(f"  <- {x.frm:#x} (type={x.type}) in {f.start_ea:#x}" if f else f"  <- {x.frm:#x} (data)")

p("\n=== 5. SEARCH FOR 'SV_AddTestClient' OR 'bot' XUID STRINGS ===")
for s in idautils.Strings():
    sv = str(s)
    sl = sv.lower()
    if any(k in sl for k in ["testclient", "addbot", "bot_", "cl_bot", "sv_addtestclient", "spawnbot", "0xffffffff"]):
        xrefs = [x.frm for x in idautils.XrefsTo(s.ea)]
        frefs = [f"{frm:#x}({ida_funcs.get_func(frm).start_ea:#x})" if ida_funcs.get_func(frm) else f"{frm:#x}(data)" for frm in xrefs[:8]]
        p(f"STR {s.ea:#x}: {sv!r} -> {', '.join(frefs)}")

out.close()
idapro.close_database(False)
print("DONE script4")
