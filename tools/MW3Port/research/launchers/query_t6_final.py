import idapro
import ida_funcs
import ida_hexrays
import ida_bytes
import idautils
import idaapi

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
import paths

DB = os.path.join(paths.REA_PROJ, "t6mp.exe")
OUT = os.path.join(HERE, "t6_final_checks.c")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []

    # Check data xrefs to gravityScale (0xc46c40) and projectileSpeedUp (0xc678b4)
    for ea, lbl in [(0x00C46C40, "gravityScale"), (0x00C678B4, "projectileSpeedUp"), (0x00C04BB4, "projectileSpeedRelativeUp"), (0x00BECD34, "projectileSpeedForward"), (0x00C2F228, "projectileTakeParentVel")]:
        lines.append(f"// DATA XREFS TO {lbl} ({hex(ea)}):")
        for xr in idautils.XrefsTo(ea):
            lines.append(f"//   at {hex(xr.frm)}")

    # Check weapon enum pointer arrays used by weapon parser (0x104b9e0..0x104ba38)
    lines.append("\n// XREFS TO 0x104b9e0..0x104ba3c and 0x104bb64..0x104bb88:")
    for ea in list(range(0x0104B9DC, 0x0104BA40, 4)) + [0x0104BB64]:
        xrefs = [hex(x.frm) for x in idautils.XrefsTo(ea)]
        p = ida_bytes.get_dword(ea)
        s = ida_bytes.get_strlit_contents(p, -1, idaapi.STRTYPE_C) if 0x400000 < p < 0x2000000 else None
        if xrefs or s:
            lines.append(f"//   {hex(ea)} ({s.decode('latin1','replace') if s else hex(p)}): xrefs={xrefs}")

    # Decompile 0x6eb3a0, 0x8565e0, 0x4c6320, 0x833530, 0x8383d0
    for fea in [0x006EB3A0, 0x008565E0, 0x004C6320, 0x00833530, 0x008383D0]:
        f = ida_funcs.get_func(fea)
        if f:
            lines.append(f"\n// sub_{fea:X} @ {hex(f.start_ea)} - {hex(f.end_ea)}")
            try:
                lines.append(str(ida_hexrays.decompile(f)))
            except Exception as e:
                lines.append(f"// ERR: {e}")

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {len(lines)} parts to {OUT}")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
