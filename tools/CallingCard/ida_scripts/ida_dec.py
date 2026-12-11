import sys, idapro
idapro.open_database(sys.argv[1], True)
import idautils, ida_hexrays, ida_funcs, ida_name, idc
out = open(sys.argv[2], 'w', encoding='utf-8')
def p(*a): print(*a, file=out)
ida_hexrays.init_hexrays_plugin()
for a in sys.argv[3:]:
    fea = int(a,16)
    f = ida_funcs.get_func(fea)
    if f: fea = f.start_ea
    try:
        txt = str(ida_hexrays.decompile(fea))
    except Exception as e:
        txt = f"decomp fail: {e}"
    callers = sorted({ida_funcs.get_func(x).start_ea for x in idautils.CodeRefsTo(fea,0) if ida_funcs.get_func(x)})
    p(f"\n===== {fea:#x} callers={len(callers)}: {' '.join(hex(c) for c in callers[:40])}")
    p(txt if len(txt)<12000 else txt[:12000]+"\n...TRUNC")
idapro.close_database(False)
