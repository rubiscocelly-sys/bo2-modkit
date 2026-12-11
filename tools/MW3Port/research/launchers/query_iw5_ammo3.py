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
OUT = os.path.join(HERE, "iw5_ammo2.c")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []

    # 1. Check perk table around 0x8adb74 ('specialty_extraammo')
    lines.append("// === PERK TABLE AROUND 0x8adb74 ===")
    for i in range(-10, 20):
        ea = 0x008ADB74 + i * 4
        p = ida_bytes.get_dword(ea)
        s = ida_bytes.get_strlit_contents(p, -1, idaapi.STRTYPE_C) if 0x400000 < p < 0x2000000 else None
        xrs = [hex(x.frm) for x in idautils.XrefsTo(ea)]
        lines.append(f"// [{i:+d}] {hex(ea)} -> {s.decode('latin1','replace') if s else hex(p)!r} xrefs={xrs}")

    # 2. Decompile 0x5ed700 (GAME_PICKUP_AMMO), 0x62a230 (stockAmmo/clipAmmo), 0x5eeb70 (Give all weapons)
    seed_funcs = [0x005ED700, 0x0062A230, 0x005EEB70, 0x004F10C0]
    seen = set()
    callees = set()
    for fea in seed_funcs:
        f = ida_funcs.get_func(fea)
        if not f:
            continue
        seen.add(fea)
        lines.append(f"\n// === SEED sub_{fea:X} @ {hex(f.start_ea)} - {hex(f.end_ea)} ===")
        try:
            lines.append(str(ida_hexrays.decompile(f)))
        except Exception as e:
            lines.append(f"// ERR: {e}")
        for item in idautils.FuncItems(f.start_ea):
            for xr in idautils.XrefsFrom(item, 0):
                if xr.type in (idaapi.fl_CF, idaapi.fl_CN):
                    cf = ida_funcs.get_func(xr.to)
                    if cf and cf.start_ea not in seen:
                        callees.add(cf.start_ea)

    # Also find callers of 0x5ed700 or callees inside 0x5ed700
    lines.append("\n// === CALLEES OF 0x5ed700 ===")
    f5e = ida_funcs.get_func(0x005ED700)
    if f5e:
        c5e = set()
        for item in idautils.FuncItems(f5e.start_ea):
            for xr in idautils.XrefsFrom(item, 0):
                if xr.type in (idaapi.fl_CF, idaapi.fl_CN):
                    cf = ida_funcs.get_func(xr.to)
                    if cf:
                        c5e.add(cf.start_ea)
        for fea in sorted(c5e):
            if fea in seen:
                continue
            seen.add(fea)
            f = ida_funcs.get_func(fea)
            lines.append(f"\n// sub_{fea:X} @ {hex(f.start_ea)} - {hex(f.end_ea)}")
            try:
                lines.append(str(ida_hexrays.decompile(f)))
            except Exception as e:
                lines.append(f"// ERR: {e}")

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote iw5_ammo2.c ({len(seen)} funcs)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
