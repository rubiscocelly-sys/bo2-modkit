import sys, idapro
idapro.open_database(sys.argv[1], True)
import idc
out=open(sys.argv[2],'w')
for rng in sys.argv[3:]:
    a,b=[int(x,16) for x in rng.split('-')]
    out.write(f"--- {a:#x}\n"); ea=a
    while ea<b:
        out.write(f"{ea:#x}: {idc.generate_disasm_line(ea,0)}\n"); ea=idc.next_head(ea,b+16)
idapro.close_database(False)
