import idapro
import ida_funcs
import ida_hexrays
import ida_bytes
import ida_name
import idautils
import idaapi
import idc

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
import paths

DB = os.path.join(paths.REA_PROJ, "iw5mp.exe")
OUT = os.path.join(HERE, "iw5_details.c")

TARGET_FUNCS = [
    0x004F6430,
    0x005F0A90,
    0x0050A9B0,
    0x00475E70,
    0x0053D4E0,
    0x004EBC30,
    0x0041C2B0,
    0x00442E20,
    0x00414510,
    0x004F0890,
    0x004AAE40,
    0x0040FCD0,
]

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()

    lines = []
    lines.append("// === STRINGS & ENUM TABLES ===")
    for s in idautils.Strings():
        sv = str(s)
        if sv in ("rocketlauncher", "grenade", "Sidewinder", "Javelin", "Hellfire", "projectileSpeedUp", "projectileSpeedForward", "projectileSpeed", "destabilizeDistance", "destabilizationCurvatureMax", "destabilizationRateTime", "projectileCurvature", "timeToAccelerate", "projectileActivateDist"):
            lines.append(f"// STR {hex(s.ea)}: {sv!r}")
            for xr in idautils.XrefsTo(s.ea):
                f = ida_funcs.get_func(xr.frm)
                lines.append(f"//   XREF from {hex(xr.frm)} (func {hex(f.start_ea) if f else 'None'})")
                # If in data table, show surrounding pointers
                if not f:
                    base = xr.frm - 28
                    for k in range(12):
                        p = ida_bytes.get_dword(base + k * 4)
                        ps = ida_bytes.get_strlit_contents(p, -1, idaapi.STRTYPE_C) if 0x400000 < p < 0x2000000 else None
                        if ps:
                            lines.append(f"//     tbl[{hex(base + k*4)}] -> {ps.decode('latin1', 'replace')!r}")

    # Check WeaponDef field table or strings near projectileSpeed in iw5mp
    lines.append("\n// === DECOMPILATION ===")
    for fea in TARGET_FUNCS:
        f = ida_funcs.get_func(fea)
        if not f:
            lines.append(f"// NO FUNC AT {hex(fea)}")
            continue
        name = ida_name.get_name(f.start_ea) or f"sub_{f.start_ea:X}"
        lines.append(f"\n// ----------------------------------------")
        lines.append(f"// {name} @ {hex(f.start_ea)} - {hex(f.end_ea)}")
        try:
            cfunc = ida_hexrays.decompile(f)
            lines.append(str(cfunc))
        except Exception as e:
            lines.append(f"// DECOMPILE ERROR: {e}")

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {len(lines)} lines to {OUT}")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
