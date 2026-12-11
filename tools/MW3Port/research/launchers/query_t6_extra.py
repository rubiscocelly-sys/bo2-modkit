import idapro
import ida_funcs
import ida_hexrays
import ida_bytes
import ida_name
import idautils
import idaapi

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
import paths

DB = os.path.join(paths.REA_PROJ, "t6mp.exe")
OUT = os.path.join(HERE, "t6_extra.c")

def dump_ptr_table(lines, label, start_ea, count):
    lines.append(f"// {label} @ {hex(start_ea)}")
    for i in range(count):
        p = ida_bytes.get_dword(start_ea + i * 4)
        s = ida_bytes.get_strlit_contents(p, -1, idaapi.STRTYPE_C) if 0x400000 < p < 0x2000000 else None
        lines.append(f"//   [{i}] {hex(start_ea + i*4)} -> {s.decode('latin1', 'replace') if s else hex(p)!r}")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []

    dump_ptr_table(lines, "t6_weapon_enums", 0x0104B9D0, 128)

    lines.append("\n// === CALLERS ===")
    for ea in [0x005405A0, 0x006A9EB0, 0x004D93A0, 0x006AEA00, 0x00458170, 0x005BFE10, 0x006C7D30]:
        fname = ida_name.get_name(ea) or hex(ea)
        lines.append(f"// Callers of {fname} ({hex(ea)}):")
        for xr in idautils.XrefsTo(ea):
            f = ida_funcs.get_func(xr.frm)
            lines.append(f"//   from {hex(xr.frm)} in {hex(f.start_ea) if f else 'None'}")

    # Xrefs to guidedMissileType strings at 0x104bb68 or projectileTakeParentVel/gravityScale
    lines.append("\n// === EXTRA DECOMPILATION ===")
    for fea in [0x005BFE10, 0x00835E90, 0x006C7D30, 0x00474900, 0x004143C0, 0x00832700, 0x00831E40, 0x00952B90]:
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
