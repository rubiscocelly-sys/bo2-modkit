import sys, idapro
idapro.open_database(sys.argv[1], True)
import idaapi, idautils, ida_bytes, ida_hexrays, idc, ida_funcs
out = open(sys.argv[2], 'w', encoding='utf-8')
def p(*a): print(*a, file=out)
targets = ["EmblemPlayerBackgroundMaterial","emblem_bg_default","EmblemPlayerEmblemMaterial","emblemsOrBackings","GetPlayerCardBacking"]
strs = {str(s): s.ea for s in idautils.Strings()}
for t in targets:
    hits = [ (k,v) for k,v in strs.items() if t.lower() in k.lower()]
    for k,ea in hits[:8]:
        p(f"STR {ea:#x} {k!r}")
        for x in idautils.XrefsTo(ea):
            f = ida_funcs.get_func(x.frm)
            p(f"   xref from {x.frm:#x} func {f.start_ea:#x}" if f else f"   xref from {x.frm:#x} (data)")
            if not f:
                # table entry: dump neighbors
                for off in (-8,-4,4,8):
                    v = ida_bytes.get_dword(x.frm+off); p(f"      [{off:+d}] {v:#x}")
idapro.close_database(False)
