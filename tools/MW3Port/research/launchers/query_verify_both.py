import os
import sys
import idapro
import idaapi
import ida_bytes
import ida_funcs
import ida_hexrays
import ida_name
import idautils

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
import paths

def decomp_list(db_path, out_path, eas):
    idapro.open_database(db_path, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()
    lines = []
    for ea in eas:
        f = ida_funcs.get_func(ea)
        if not f:
            lines.append(f"// NO FUNC at {ea:#x}")
            continue
        lines.append(f"// === {ida_name.get_name(f.start_ea)} @ {f.start_ea:#x}..{f.end_ea:#x} ===")
        try:
            lines.append(str(ida_hexrays.decompile(f.start_ea)))
        except Exception as e:
            lines.append(f"// ERR: {e}")
    # For iw5mp, also check weapon getters around 0x5FD400..0x5FDE00 and xrefs to 0x47ED20(idx 13) in t6mp
    if "iw5mp" in db_path.lower():
        lines.append("\n// === IW5 FUNCS 0x5FD200..0x5FDC00 ===")
        for fea in idautils.Functions(0x005FD200, 0x005FDC00):
            f = ida_funcs.get_func(fea)
            lines.append(f"// func {fea:#x}")
            try:
                lines.append(str(ida_hexrays.decompile(fea)))
            except Exception as e:
                lines.append(f"// ERR: {e}")
        # Also dump callers of 0x51AAE0
        lines.append("\n// === IW5 XREFS TO 0x51AAE0 ===")
        for x in idautils.XrefsTo(0x0051AAE0):
            f = ida_funcs.get_func(x.frm)
            lines.append(f"//   {x.frm:#x} in {f.start_ea if f else 0:#x}")
    else:
        # In t6mp, check GSC weaponmaxammo / weaponstartammo / weaponclipsize handlers via Scr_GetMethod/Scr_GetFunction or xrefs to sub_574AC0 / sub_5B4410 / sub_47ED20
        lines.append("\n// === T6 XREFS TO perk_extra (idx 13) in sub_47ED20 ===")
        for x in idautils.XrefsTo(0x0047ED20):
            f = ida_funcs.get_func(x.frm)
            if f:
                # check if decomp mentions ', 13)'
                try:
                    s = str(ida_hexrays.decompile(f.start_ea))
                    if ", 13)" in s or "13);" in s or "0xD" in s:
                        lines.append(f"// MATCH idx 13 in {f.start_ea:#x}:\n{s}")
                except Exception:
                    pass
    with open(out_path, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {out_path} ({len(lines)} lines)")
    idapro.close_database(False)

decomp_list(
    os.path.join(paths.REA_PROJ, "iw5mp.exe"),
    os.path.join(HERE, "iw5_ammo6.c"),
    [0x0051AAE0, 0x00583B70, 0x0040E160, 0x0040C100, 0x00536810, 0x0053A8F0]
)
decomp_list(
    os.path.join(paths.REA_PROJ, "t6mp.exe"),
    os.path.join(HERE, "t6_ammo6.c"),
    [0x005225F0, 0x005C35B0, 0x0057A650, 0x0040DBB0, 0x00522EB0, 0x00523EE0, 0x00826BE0, 0x00826E00, 0x008308A0, 0x005F1920]
)
