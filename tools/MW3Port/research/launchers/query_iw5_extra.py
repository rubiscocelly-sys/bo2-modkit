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

DB = os.path.join(paths.REA_PROJ, "iw5mp.exe")
OUT = os.path.join(HERE, "iw5_extra.c")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []

    lines.append("// === IW5 ENUM POINTER TABLE 0x8ade70..0x8adf50 ===")
    for i in range(56):
        ea = 0x008ADE70 + i * 4
        p = ida_bytes.get_dword(ea)
        s = ida_bytes.get_strlit_contents(p, -1, idaapi.STRTYPE_C) if 0x400000 < p < 0x2000000 else None
        lines.append(f"//   [{i}] {hex(ea)} -> {s.decode('latin1', 'replace') if s else hex(p)!r}")

    # Find callers of sub_4AAE40, sub_4BC680, sub_442E20, sub_4F6430
    lines.append("\n// === CALLERS ===")
    for ea in [0x004AAE40, 0x004BC680, 0x00442E20, 0x004F6430, 0x004DEEE0]:
        lines.append(f"// Callers of {hex(ea)}:")
        for xr in idautils.XrefsTo(ea):
            f = ida_funcs.get_func(xr.frm)
            lines.append(f"//   from {hex(xr.frm)} in {hex(f.start_ea) if f else 'None'}")

    for fea in [0x006071F0, 0x00413690, 0x004B53F0, 0x0052BA70]:
        f = ida_funcs.get_func(fea)
        if not f:
            lines.append(f"// NO FUNC AT {hex(fea)}")
            continue
        lines.append(f"\n// sub_{fea:X} @ {hex(f.start_ea)} - {hex(f.end_ea)}")
        try:
            lines.append(str(ida_hexrays.decompile(f)))
        except Exception as e:
            lines.append(f"// ERR: {e}")

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {len(lines)} lines to {OUT}")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
