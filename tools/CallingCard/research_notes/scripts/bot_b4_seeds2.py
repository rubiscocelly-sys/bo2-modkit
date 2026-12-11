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


# 1. 0x486050 (xref to unk_2F43020)
dump_decomp(0x486050, "sub_486050 (xref to unk_2F43020)")

# 2. Find writes to dword_113F18C
p("\n=== Writes to dword_113F18C ===")
for ref in idautils.DataRefsTo(0x113F18C):
    dis = idc.generate_disasm_line(ref, 0)
    if "mov     dword_113F18C," in dis:
        f = ida_funcs.get_func(ref)
        p(f"  {ref:#08x} in {hex(f.start_ea) if f else 'no_func'}: {dis}")

# 3. Search for 'sv_serverid' or 'mapname' or 'sv_mapname' using find_bytes
for pat_str in ("sv_serverid", "sv_mapname", "ui_mapname", "g_gametype"):
    hex_pat = " ".join(f"{ord(c):02x}" for c in pat_str)
    ea = ida_bytes.find_bytes(hex_pat, 0xB00000, range_end=0xE00000)
    if ea != idc.BADADDR:
        refs = [hex(r) for r in idautils.DataRefsTo(ea)]
        p(f"\nString {pat_str!r} @ {ea:#08x} -> refs: {' '.join(refs[:10])}")
        for r in idautils.DataRefsTo(ea):
            f = ida_funcs.get_func(r)
            if f:
                dump_decomp(f.start_ea, f"ref_{pat_str}_{f.start_ea:#x}", limit=5000)
                break

out.close()
idapro.close_database(False)
