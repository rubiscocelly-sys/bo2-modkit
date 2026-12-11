import sys, os, idapro

db_path = sys.argv[1]
out_path = sys.argv[2]

idapro.open_database(db_path, True)

import idaapi, idautils, ida_bytes, ida_hexrays, ida_funcs, ida_name, idc

ida_hexrays.init_hexrays_plugin()
out = open(out_path, "w", encoding="utf-8")

def p(*args):
    print(*args, file=out)

def dump_func(ea, max_len=16000):
    f = ida_funcs.get_func(ea)
    fea = f.start_ea if f else ea
    name = ida_name.get_name(fea)
    callers = sorted({
        ida_funcs.get_func(x).start_ea
        for x in idautils.CodeRefsTo(fea, 0)
        if ida_funcs.get_func(x)
    })
    drefs = sorted({x.frm for x in idautils.DataRefsTo(fea)})
    p(f"\n==================== FUNC {fea:#x} ({name}) ====================")
    p(f"code callers ({len(callers)}): {' '.join(hex(c) for c in callers[:50])}")
    if drefs:
        p(f"data refs ({len(drefs)}): {' '.join(hex(d) for d in drefs[:30])}")
    # find string literals referenced in this function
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
            p("strings in func:")
            for iea, dr, sv in strs[:40]:
                p(f"  {iea:#x} -> {dr:#x}: {sv!r}")
    try:
        c = ida_hexrays.decompile(fea)
        txt = str(c)
        p(txt if len(txt) <= max_len else txt[:max_len] + "\n...TRUNC")
    except Exception as e:
        p(f"decompile failed: {e}")

p("=== 1. ALL 9 CALLERS OF sub_6EB060 + CORE CACHE FUNCS ===")
callers_6eb060 = [
    0x425e80, 0x4b69c0, 0x4b83c0, 0x54f120, 0x569520,
    0x5aebf0, 0x5dee50, 0x696170, 0x6b54a0
]
core_funcs = [0x6eb060, 0x4e8b80, 0x5e05b0, 0x91a950]

for ea in callers_6eb060 + core_funcs:
    dump_func(ea)

p("\n=== 2. XREFS TO TYPE TABLE (0x1020AE0 .. 0x1020B44) ===")
for ea in range(0x1020AE0, 0x1020B44, 4):
    xrefs = list(idautils.XrefsTo(ea))
    if xrefs:
        p(f"table+{(ea-0x1020AE0):#x} ({ea:#x}, val={ida_bytes.get_dword(ea):#x}):")
        for x in xrefs:
            f = ida_funcs.get_func(x.frm)
            p(f"  <- {x.frm:#x} (type={x.type}) in func {f.start_ea:#x} ({ida_name.get_name(f.start_ea)})" if f else f"  <- {x.frm:#x} (data)")

p("\n=== 3. XREFS TO POOL 0x2F382B0 .. 0x2F3E9A0 ===")
# Check entire range byte by byte for IDA xrefs
pool_start = 0x2F382B0
pool_end = 0x2F382B0 + 18 * 0x5B8
p(f"Pool range: {pool_start:#x} .. {pool_end:#x} (size={pool_end - pool_start:#x})")
for ea in range(pool_start - 0x20, pool_end + 4):
    xrefs = list(idautils.XrefsTo(ea))
    if xrefs:
        for x in xrefs:
            f = ida_funcs.get_func(x.frm)
            p(f"  {ea:#x} <- {x.frm:#x} (type={x.type}) in {f.start_ea:#x} ({ida_name.get_name(f.start_ea)})" if f else f"  {ea:#x} <- {x.frm:#x} (data)")

p("\n=== 4. XREFS TO HASH TABLE 0x2F43020 .. 0x2F43C20 ===")
for ea in range(0x2F43020, 0x2F43C20):
    xrefs = list(idautils.XrefsTo(ea))
    if xrefs:
        for x in xrefs:
            f = ida_funcs.get_func(x.frm)
            p(f"  {ea:#x} <- {x.frm:#x} in {f.start_ea:#x}" if f else f"  {ea:#x} <- {x.frm:#x} (data)")

p("\n=== 5. RELEVANT STRINGS SEARCH ===")
keywords = ["bdProfile", "publicprofile", "getPublicInfo", "setPublicInfo", "SV_AddTestClient", "addtestclient", "TestClient", "xuid", "emblem_bg_default", "EmblemPlayer", "SpectatePlayer", "PlayerCard"]
for s in idautils.Strings():
    sv = str(s)
    for kw in keywords:
        if kw.lower() in sv.lower():
            xrefs = [x.frm for x in idautils.XrefsTo(s.ea)]
            frefs = []
            for frm in xrefs[:10]:
                f = ida_funcs.get_func(frm)
                frefs.append(f"{frm:#x}({f.start_ea:#x})" if f else f"{frm:#x}(data)")
            p(f"STR {s.ea:#x}: {sv!r} -> {', '.join(frefs)}")
            break

out.close()
idapro.close_database(False)
print("DONE script1")
