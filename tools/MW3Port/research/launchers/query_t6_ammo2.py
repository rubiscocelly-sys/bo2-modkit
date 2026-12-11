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
OUT = os.path.join(HERE, "t6_ammo2.c")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []

    # 1. Walk 0xd6dc00..0xd6f600 to find pointers that have code xrefs (start of method/builtin tables)
    lines.append("// === XREFS INTO GSC METHOD TABLE 0xd6d800..0xd6f800 ===")
    table_funcs = set()
    for ea in range(0x00D6D800, 0x00D6F800, 4):
        xrs = list(idautils.XrefsTo(ea))
        if xrs:
            p = ida_bytes.get_dword(ea)
            s = ida_bytes.get_strlit_contents(p, -1, idaapi.STRTYPE_C) if 0x400000 < p < 0x2000000 else None
            lines.append(f"// tbl {hex(ea)} ({s.decode('latin1','replace') if s else hex(p)}): xrefs={[hex(x.frm) for x in xrs]}")
            for x in xrs:
                f = ida_funcs.get_func(x.frm)
                if f:
                    table_funcs.add(f.start_ea)

    # Also find xrefs to 0x1049714 ('specialty_extraammo' table)
    lines.append("\n// === XREFS AROUND specialty_extraammo (0x1049680..0x1049800) ===")
    for ea in range(0x01049680, 0x01049800, 4):
        xrs = list(idautils.XrefsTo(ea))
        p = ida_bytes.get_dword(ea)
        s = ida_bytes.get_strlit_contents(p, -1, idaapi.STRTYPE_C) if 0x400000 < p < 0x2000000 else None
        if xrs or (s and b"extra" in s.lower()):
            lines.append(f"// perk {hex(ea)} ({s.decode('latin1','replace') if s else hex(p)}): xrefs={[hex(x.frm) for x in xrs]}")
            for x in xrs:
                f = ida_funcs.get_func(x.frm)
                if f:
                    table_funcs.add(f.start_ea)

    # 2. Search GSC / ammo / pickup strings
    for s in idautils.Strings():
        sv = str(s)
        sl = sv.lower()
        if any(k in sl for k in ("pickup_ammo", "pickup_cliponly", "giveweapon", "givestartammo", "givemaxammo", "perk_extraammo", "mp/statstable.csv")):
            lines.append(f"// STR {hex(s.ea)}: {sv!r} -> {[hex(x.frm) for x in idautils.XrefsTo(s.ea)]}")
            for x in idautils.XrefsTo(s.ea):
                f = ida_funcs.get_func(x.frm)
                if f:
                    table_funcs.add(f.start_ea)

    # 3. Decompile candidate ammo funcs from t6_ammo.c + table_funcs
    ammo_funcs = [
        0x00415980, 0x004587D0, 0x004653C0, 0x00482E90, 0x00498C00,
        0x004C2FA0, 0x004E8500, 0x00528FF0, 0x00574AC0, 0x005C4900,
        0x005E99D0, 0x0063E0D0, 0x00679260, 0x0068AE40, 0x00821D90,
        0x00830390, 0x00830550, 0x00831200, 0x0084DF20, 0x0084DFD0,
        0x00869DD0, 0x00900850, 0x00900B60, 0x009A9D00, 0x009B7970,
        0x00ACC880, 0x00ACC9D0, 0x00ACCAC0, 0x00AF0EC0, 0x00AF0FF0,
        0x00AF6C60, 0x00AF6CE0,
    ]
    seen = set()
    for fea in sorted(set(ammo_funcs) | table_funcs):
        if fea in seen:
            continue
        seen.add(fea)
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
    print(f"Wrote t6_ammo2.c ({len(seen)} funcs)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
