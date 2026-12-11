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

DB = os.path.join(paths.REA_PROJ, "t6mp.exe")
OUT = os.path.join(HERE, "t6_ammo5.c")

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
    to_decomp = set([0x00432400, 0x005B4410, 0x00506630, 0x0061C2D0, 0x00554D60, 0x006D2B60, 0x0052E780])

    # 1. Inspect 0x00432459 (where sub_821EC0 was called from!)
    f_432 = ida_funcs.get_func(0x00432459)
    lines.append(f"// 0x432459 get_func = {f_432}")
    if f_432:
        to_decomp.add(f_432.start_ea)
    else:
        # Disassemble 0x432410..0x4324B0
        lines.append("// Disasm 0x432410..0x4324B0:")
        ea = 0x00432410
        while ea < 0x004324B0:
            lines.append(f"//   {ea:#x}: {idc.GetDisasm(ea)}")
            ea = idc.next_head(ea)

    # 2. Find references to dword_323EC0C (perk_scavenger_clip_multiplier) & callers of sub_47ED20
    lines.append("\n// === XREFS TO dword_323EC0C (perk_scavenger_clip_multiplier) ===")
    for frm, fstart, fname, tp in callers(0x0323EC0C):
        lines.append(f"//   {frm:#x} in {fname} ({fstart:#x})")
        if fstart:
            to_decomp.add(fstart)

    lines.append("\n// === XREFS TO sub_47ED20 & sub_554440 & sub_409680 ===")
    for target in (0x0047ED20, 0x00554440, 0x00409680):
        cs = callers(target)
        lines.append(f"// Callers of {target:#x} [{len(cs)}]:")
        for frm, fstart, fname, tp in cs[:60]:
            lines.append(f"//   {frm:#x} in {fname} ({fstart:#x}) type={tp}")
            # Check nearby disasm for push 13 (0xD, extraammo) or 53 (0x35, scavenger)
            if target == 0x0047ED20 and fstart:
                prev = idc.prev_head(frm)
                prev2 = idc.prev_head(prev)
                d1 = idc.GetDisasm(prev)
                d2 = idc.GetDisasm(prev2)
                if "0Dh" in d1 or "0Dh" in d2 or "35h" in d1 or "35h" in d2 or "13" in d1 or "53" in d1:
                    lines.append(f"//     MATCH PERK ARG: {d2} | {d1}")
                    to_decomp.add(fstart)

    # 3. Search for 'givestartammo' handler via 0x00C729D8 fn id 0x324 or xrefs to 0x4324...
    # Also check functions calling sub_508300 (G_GetWeaponForName) near 0x432000..0x433000 or 0x554000..0x555000
    lines.append("\n// === Callers of 0x508300 in 0x400000..0x850000 containing 'Give' ===")
    for frm, fstart, fname, tp in callers(0x00508300):
        lines.append(f"//   sub_508300 xref {frm:#x} in {fname} ({fstart:#x})")

    lines.append("\n// === DECOMPILATIONS ===")
    for ea in sorted(to_decomp):
        lines.append(decomp(ea))

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {OUT} ({len(lines)} lines)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
