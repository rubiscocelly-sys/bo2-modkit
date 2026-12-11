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


def dump_decomp(ea, title, limit=10000):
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


# B2: where +0xE4AC (58540) is written and read
dump_decomp(0x4A5E50, "sub_4A5E50 (writes +0xE4AC)")
dump_decomp(0x44AF90, "sub_44AF90")
dump_decomp(0x4EEB60, "sub_4EEB60")

# B3: sub_98BF60 and sub_5E05B0
dump_decomp(0x98BF60, "sub_98BF60 (caller of sub_98BCD0)")
dump_decomp(0x5E05B0, "sub_5E05B0 (cache clear)")

# B3: search strings in exe for emblem / playercard / backing / cardBackground
p("\n=== STRINGS matching emblem/playercard/backing/cardBackground ===")
for s in idautils.Strings():
    st = str(s)
    low = st.lower()
    if any(k in low for k in ("emblem_bg", "emblemsorbackings", "playercard", "cardbackground", "emblembackground", "setupplayeremblem")):
        refs = [hex(r) for r in idautils.DataRefsTo(s.ea)]
        p(f"  {s.ea:#08x}: {st!r} -> refs: {' '.join(refs[:10])}")

out.close()
idapro.close_database(False)
