import sys, idapro
idapro.open_database(sys.argv[1], True)
import idc, idautils, ida_funcs
out=open(sys.argv[2],'w')
for t in sys.argv[3:]:
    t=int(t,16)
    out.write(f"===== calls to {t:#x}\n")
    for x in sorted(idautils.CodeRefsTo(t,0)):
        f=ida_funcs.get_func(x)
        out.write(f"-- call at {x:#x} in {f.start_ea if f else 0:#x}  bytes={idc.get_bytes(x,5).hex()}\n")
        ea=x
        prev=[]
        for _ in range(8):
            ea=idc.prev_head(ea); prev.append(ea)
        for e in reversed(prev): out.write(f"   {e:#x}: {idc.generate_disasm_line(e,0)}\n")
        out.write(f"   {x:#x}: {idc.generate_disasm_line(x,0)}\n")
        e=idc.next_head(x)
        for _ in range(3): out.write(f"   {e:#x}: {idc.generate_disasm_line(e,0)}\n"); e=idc.next_head(e)
idapro.close_database(False)
