import os
import sys
import idapro
import idaapi
import ida_funcs
import ida_hexrays
import idautils

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
import paths

def run_t6():
    idapro.open_database(os.path.join(paths.REA_PROJ, "t6mp.exe"), True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []
    for ea in [0x009735B0, 0x00821D90, 0x00574AC0, 0x0067AE70, 0x00554440, 0x005B4410]:
        f = ida_funcs.get_func(ea)
        lines.append(f"// === {ea:#x} ===")
        if f:
            lines.append(str(ida_hexrays.decompile(f.start_ea)))
        else:
            lines.append("// NO FUNC")
    # Also check strings for statstable
    for s in idautils.Strings():
        if "statstable" in str(s).lower():
            xrs = [hex(x.frm) for x in idautils.XrefsTo(s.ea)]
            lines.append(f"// STR {s.ea:#x}: {str(s)!r} -> {xrs}")
            for x in idautils.XrefsTo(s.ea):
                f = ida_funcs.get_func(x.frm)
                if f:
                    lines.append(f"// caller {f.start_ea:#x}:")
                    try:
                        lines.append(str(ida_hexrays.decompile(f.start_ea)))
                    except Exception as e:
                        lines.append(f"// ERR {e}")
    out = os.path.join(HERE, "t6_ammo7.c")
    with open(out, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {out}")
    idapro.close_database(False)

run_t6()
