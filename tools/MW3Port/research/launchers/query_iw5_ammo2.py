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
OUT = os.path.join(HERE, "iw5_ammo_search.txt")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    lines = []

    lines.append("=== AMMO / GIVEWEAPON / CLIP STRINGS ===")
    for s in idautils.Strings():
        sv = str(s)
        sl = sv.lower()
        if any(k in sl for k in ("ammo", "clip", "giveweapon", "weapon", "stock", "pickup")):
            if len(sv) < 120:
                xr_funcs = []
                for xr in idautils.XrefsTo(s.ea):
                    f = ida_funcs.get_func(xr.frm)
                    xr_funcs.append(hex(f.start_ea) if f else f"data:{hex(xr.frm)}")
                if xr_funcs:
                    lines.append(f"{hex(s.ea)}: {sv!r} -> {xr_funcs[:8]}")

    # Check GSC player method table near 0x7ef7e8 / 0x8adb74 or look for 'giveweapon' / 'givestartammo' substring
    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {len(lines)} lines")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
