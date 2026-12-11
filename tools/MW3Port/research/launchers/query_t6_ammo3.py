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
OUT = os.path.join(HERE, "t6_ammo3.c")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []

    # 1. Check xrefs to 0x409680 (PlayerCmd_GiveWeapon), 0x568780 (G_GivePlayerWeapon),
    # 0x574ac0, 0x821d90, 0x84df20, 0x84dfd0, 0x5b4410, 0x471050, 0x6b9180, 0x830950, 0x8310d0
    seeds = [
        0x00409680, 0x00568780, 0x00574AC0, 0x00821D90, 0x0084DF20, 0x0084DFD0,
        0x005B4410, 0x00471050, 0x006B9180, 0x00830950, 0x008310D0,
    ]
    to_decomp = set(seeds)
    lines.append("// === XREFS TO KEY AMMO / GIVEWEAPON FUNCS ===")
    for ea in seeds:
        xrs = list(idautils.XrefsTo(ea))
        lines.append(f"// Xrefs to {hex(ea)}: count={len(xrs)}")
        for xr in xrs[:25]:
            f = ida_funcs.get_func(xr.frm)
            if f:
                lines.append(f"//   code from {hex(xr.frm)} in {hex(f.start_ea)}")
                if ea in (0x00409680, 0x00574AC0, 0x00821D90, 0x0084DF20, 0x0084DFD0, 0x00568780):
                    to_decomp.add(f.start_ea)
            else:
                lines.append(f"//   data from {hex(xr.frm)}")

    # Find GSC PlayerCmd table entry for 0x00409680 -> dump +/- 15 entries around it!
    lines.append("\n// === GSC METHOD TABLE AROUND 0x409680 ===")
    for xr in idautils.XrefsTo(0x00409680):
        if not ida_funcs.get_func(xr.frm):
            base = xr.frm - 12 * 15
            for k in range(40):
                e = base + k * 12
                p0 = ida_bytes.get_dword(e)
                p1 = ida_bytes.get_dword(e + 4)
                p2 = ida_bytes.get_dword(e + 8)
                s = ida_bytes.get_strlit_contents(p0, -1, idaapi.STRTYPE_C) if 0x400000 < p0 < 0x2000000 else None
                if s or ida_funcs.get_func(p1):
                    ns = s.decode("latin1", "replace") if s else hex(p0)
                    lines.append(f"//   {hex(e)}: {ns!r} -> func={hex(p1)}, dev={p2}")
                    if s and any(w in ns.lower() for w in ("ammo", "give", "weapon", "clip", "stock")):
                        if ida_funcs.get_func(p1):
                            to_decomp.add(p1)

    # Also check Add_Ammo callers if found inside 0x830950 or 0x8310d0 or 0x568780
    for fea in sorted(to_decomp):
        f = ida_funcs.get_func(fea)
        if not f:
            continue
        lines.append(f"\n// sub_{fea:X} @ {hex(f.start_ea)} - {hex(f.end_ea)}")
        try:
            lines.append(str(ida_hexrays.decompile(f)))
        except Exception as e:
            lines.append(f"// ERR: {e}")

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote t6_ammo3.c ({len(to_decomp)} funcs)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
