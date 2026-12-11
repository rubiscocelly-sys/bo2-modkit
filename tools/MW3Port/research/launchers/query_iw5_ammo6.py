import idapro
import idaapi
import ida_bytes
import ida_funcs
import ida_hexrays
import ida_name
import idautils

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
import paths

DB = os.path.join(paths.REA_PROJ, "iw5mp.exe")
OUT = os.path.join(HERE, "iw5_ammo5.c")

def decomp(ea):
    f = ida_funcs.get_func(ea)
    if not f:
        return f"// NO FUNC at {ea:#x}\n"
    name = ida_name.get_name(f.start_ea)
    try:
        cf = ida_hexrays.decompile(f.start_ea)
        return f"// === {name} @ {f.start_ea:#x}..{f.end_ea:#x} ===\n{cf}\n"
    except Exception as e:
        return f"// DECOMP FAIL {name} @ {f.start_ea:#x}: {e}\n"

def callers(ea):
    res = []
    for x in idautils.XrefsTo(ea):
        f = ida_funcs.get_func(x.frm)
        fname = ida_name.get_name(f.start_ea) if f else "<data>"
        res.append((x.frm, f.start_ea if f else 0, fname, x.type))
    return res

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []

    seeds = [
        0x00560070, 0x004C7170, 0x004CF190, 0x005EDF40,
        0x00560540, 0x0043E8B0, 0x00425280, 0x004D1F20,
        0x005E4440, 0x0044EF40, 0x005E4210, 0x004D9CE0, 0x0049DC30,
        0x005317A0, 0x0055DFE0, 0x0052BA70
    ]
    to_decomp = set(seeds)

    lines.append("// === CALLERS IN MW3 ===")
    for fn in [0x005E4440, 0x0044EF40, 0x00560070, 0x004C7170, 0x004CF190, 0x005E4210]:
        cs = callers(fn)
        lines.append(f"// Callers of {fn:#x} [{len(cs)}]:")
        for frm, fstart, fname, tp in cs[:40]:
            lines.append(f"//   {frm:#x} in {fname} ({fstart:#x})")
            if fn in (0x005E4440, 0x0044EF40, 0x00560070, 0x004C7170) and fstart:
                to_decomp.add(fstart)

    # Also find PlayerCmd functions around 0x5E6000..0x5E7200 and callers of 0x47F6D0 (G_GetWeaponForName) or 0x54F9F0
    lines.append("\n// === FUNCTIONS NEAR PlayerCmd_SetWeaponAmmo (0x5E6000..0x5E7200) ===")
    for fea in idautils.Functions(0x005E5000, 0x005E7800):
        f = ida_funcs.get_func(fea)
        lines.append(f"// func {fea:#x}..{f.end_ea:#x}")
        to_decomp.add(fea)

    lines.append("\n// === DECOMPILATIONS ===")
    for ea in sorted(to_decomp):
        lines.append(decomp(ea))

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {OUT} ({len(lines)} lines)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
