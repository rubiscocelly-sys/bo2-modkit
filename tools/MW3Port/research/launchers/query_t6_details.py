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

DB = os.path.join(paths.REA_PROJ, "t6mp.exe")
OUT = os.path.join(HERE, "t6_details.c")

TARGET_FUNCS = [
    0x004D93A0,
    0x005000E0,
    0x004BB880,
    0x00833760,
    0x00833070,
    0x00458170,
    0x006AEA00,
    0x004A6460,
    0x0043EE30,
    0x009570D0,
    0x005225F0,
]

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()

    lines = []

    # 1. Dump weaponClass / guidedMissileType enum tables & gravityScale xrefs
    lines.append("// === STRINGS & TABLES ===")
    for s in idautils.Strings():
        sv = str(s)
        if sv in ("rocketlauncher", "grenade", "gravityScale", "Sidewinder", "Javelin", "Hellfire", "projectileSpeedRelativeUp", "projectileSpeedForward", "projectileSpeedUp", "projectileTakeParentVel"):
            lines.append(f"// STR {hex(s.ea)}: {sv!r}")
            for xr in idautils.XrefsTo(s.ea):
                lines.append(f"//   XREF from {hex(xr.frm)} (func {hex(ida_funcs.get_func(xr.frm).start_ea) if ida_funcs.get_func(xr.frm) else 'None'})")

    # 2. Check WeaponVariantDef table around 0x0104c734 for gravity or projectile fields
    lines.append("\n// === WEAPON FIELD TABLE CHECK (0x0104c734) ===")
    ea = 0x0104C734
    for i in range(1040):
        ptr = ida_bytes.get_dword(ea)
        off = ida_bytes.get_dword(ea + 4)
        ftype = ida_bytes.get_dword(ea + 8)
        if ptr == 0 or ptr == 0xFFFFFFFF:
            break
        name = ida_bytes.get_strlit_contents(ptr, -1, idaapi.STRTYPE_C)
        if name:
            ns = name.decode("latin1", errors="replace")
            if any(k in ns.lower() for k in ("proj", "grav", "destab", "accel", "curv", "class", "type", "guid", "steer", "ignit", "airburst", "ballistic", "fuse", "bounce", "roll", "spin")):
                lines.append(f"// [{i}] {ns}: offset={off} (0x{off:x}), type=0x{ftype:x}")
        ea += 12

    # 3. Search functions referencing 0x6c8 (1736), 0x6cc (1740), 0x6d0 (1744), 0x6d4 (1748) or string xrefs
    # Also scan operands in code segments for immediate displacements 1736..1768
    lines.append("\n// === DISPLACEMENT REFS FOR WeaponDef +1736..+1768 ===")
    target_disps = {1732, 1736, 1740, 1744, 1748, 1752, 1756, 1760, 1764}
    extra_funcs = set()
    seg = idaapi.get_segm_by_name(".text")
    if seg:
        cur = seg.start_ea
        while cur < seg.end_ea:
            insn = idaapi.insn_t()
            sz = idaapi.decode_insn(insn, cur)
            if sz <= 0:
                cur += 1
                continue
            for op in insn.ops:
                if op.type == idaapi.o_void:
                    break
                if op.type in (idaapi.o_displ, idaapi.o_phrase) and op.addr in target_disps:
                    f = ida_funcs.get_func(cur)
                    fn = hex(f.start_ea) if f else "None"
                    lines.append(f"// {hex(cur)} ({fn}): {idc.GetDisasm(cur)}")
                    if f and f.start_ea not in TARGET_FUNCS:
                        extra_funcs.add(f.start_ea)
            cur += sz

    lines.append("\n// === DECOMPILATION ===")
    all_funcs = list(TARGET_FUNCS) + sorted(extra_funcs)[:15]
    for fea in all_funcs:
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
