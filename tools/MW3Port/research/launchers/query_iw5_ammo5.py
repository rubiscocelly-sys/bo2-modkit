import idapro
import idaapi
import ida_bytes
import ida_funcs
import ida_hexrays
import ida_name
import idautils
import idc

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
import paths

DB = os.path.join(paths.REA_PROJ, "iw5mp.exe")
OUT = os.path.join(HERE, "iw5_ammo4.c")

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

    # 1. Dump perk table off_8ADB58
    lines.append("// === MW3 PERK TABLE off_8ADB58 ===")
    for i in range(64):
        ea = 0x008ADB58 + i * 4
        ptr = ida_bytes.get_dword(ea)
        s = idc.get_strlit_contents(ptr, -1, idc.STRTYPE_C) if 0x400000 < ptr < 0xB00000 else None
        if s is not None:
            lines.append(f"// idx {i:2d} @ {ea:#x} -> {ptr:#x} {s}")

    # 2. Search weapon/ammo/gsc strings
    lines.append("\n// === MW3 WEAPON & AMMO STRINGS ===")
    extra = set()
    for s in idautils.Strings():
        sv = str(s)
        sl = sv.lower()
        if any(k in sl for k in ("clipsize", "startammo", "maxammo", "sharedammocap", "givestartammo", "givemaxammo", "giveweapon", "scavenger", "extraammo", "giveall")):
            lines.append(f"// STR {s.ea:#x}: {sv!r}")
            for frm, fstart, fname, tp in callers(s.ea):
                lines.append(f"//   xref {frm:#x} ({fname} @ {fstart:#x}) type={tp}")
                if fstart:
                    extra.add(fstart)
                else:
                    for off in (-4, 0, 4, 8, 12):
                        lines.append(f"//     [{frm+off:#x}] = {ida_bytes.get_dword(frm+off):#x}")

    # 3. Callers of 0x0053A4A0, 0x0055AAE0, 0x004D1F60, 0x0040FAE0, 0x005ED700, 0x00425150
    lines.append("\n// === CALLERS IN MW3 ===")
    for fn in [0x0053A4A0, 0x0055AAE0, 0x004D1F60, 0x0040FAE0, 0x005ED700, 0x00425150]:
        cs = callers(fn)
        lines.append(f"// Callers of {fn:#x} ({ida_name.get_name(fn)}) [{len(cs)}]:")
        for frm, fstart, fname, tp in cs[:40]:
            lines.append(f"//   {frm:#x} in {fname} ({fstart:#x})")
            if fn in (0x0053A4A0, 0x0055AAE0) and fstart:
                extra.add(fstart)

    # 4. Decompile core known functions
    targets = [
        0x0053A4A0, 0x0055AAE0, 0x00401F70, 0x00464D80, 0x004AE2A0,
        0x00554A30, 0x00492C00, 0x005ED700, 0x005EEB70, 0x0040FAE0,
        0x004D1F60, 0x00425150
    ]
    for t in targets:
        extra.add(t)

    lines.append("\n// === DECOMPILATIONS ===")
    for ea in sorted(extra):
        lines.append(decomp(ea))

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {OUT} ({len(lines)} lines)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
