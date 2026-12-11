import sys, idapro
idapro.open_database(sys.argv[1], True)
import ida_bytes, ida_name, idautils, ida_funcs
out = open(sys.argv[2], 'w')
for t in range(8):
    base = 0x1020AE0 + 20*t
    vals = [ida_bytes.get_dword(base+4*i) for i in range(5)]
    out.write(f"type{t} @ {base:#x}: count={vals[0]} size={vals[1]:#x} pool={vals[2]:#x} ttl={vals[3]} dtor={vals[4]:#x} {ida_name.get_name(vals[4])}\n")
# who writes flag 2 / requests profiles: xrefs to type table
for ea in (0x1020AE0,0x1020AE8,0x1020AF4,0x1020AFC):
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        out.write(f"xref {ea:#x} <- {x.frm:#x} {f.start_ea if f else 0:#x}\n")
idapro.close_database(False)
