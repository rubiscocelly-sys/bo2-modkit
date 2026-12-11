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
OUT = os.path.join(HERE, "iw5_ammo3.c")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []

    # 1. Search strings like 'not a player', 'not an entity', 'Unknown weapon', 'Unknown item'
    lines.append("// === STRINGS & XREFS ===")
    to_decomp = set([0x00401F70, 0x00464D80, 0x004B36C0, 0x00430740, 0x0040FAE0])
    for s in idautils.Strings():
        sv = str(s)
        sl = sv.lower()
        if any(k in sl for k in ("not a player", "not an entity", "unknown weapon", "invalid weapon", "weapon %s", "perk_extra", "extraammo", "giveall")):
            xrs = [hex(x.frm) for x in idautils.XrefsTo(s.ea)]
            lines.append(f"// STR {hex(s.ea)}: {sv!r} -> {xrs}")
            for x in idautils.XrefsTo(s.ea):
                f = ida_funcs.get_func(x.frm)
                if f:
                    to_decomp.add(f.start_ea)
                    # Check if this function is in a GSC table!
                    for fx in idautils.XrefsTo(f.start_ea):
                        if not ida_funcs.get_func(fx.frm):
                            lines.append(f"//   func {hex(f.start_ea)} ref'd in data @ {hex(fx.frm)}")

    # 2. Check xrefs to 0x401f70 (stockAmmo), 0x464d80 (clipAmmo), 0x4bb460 (defaultweapon)
    for ea in [0x00401F70, 0x00464D80]:
        lines.append(f"\n// Callers of {hex(ea)}:")
        for xr in idautils.XrefsTo(ea):
            f = ida_funcs.get_func(xr.frm)
            lines.append(f"//   from {hex(xr.frm)} in {hex(f.start_ea) if f else 'None'}")
            if f:
                to_decomp.add(f.start_ea)

    # 3. Also check what sub_425161 (ref to specialty_bulletaccuracy) is -> maybe perk enum lookup!
    to_decomp.add(0x00425160)

    seen = set()
    for fea in sorted(to_decomp)[:40]:
        f = ida_funcs.get_func(fea)
        if not f or fea in seen:
            continue
        seen.add(fea)
        lines.append(f"\n// sub_{fea:X} @ {hex(f.start_ea)} - {hex(f.end_ea)}")
        try:
            lines.append(str(ida_hexrays.decompile(f)))
        except Exception as e:
            lines.append(f"// ERR: {e}")

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote iw5_ammo3.c ({len(seen)} funcs)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
