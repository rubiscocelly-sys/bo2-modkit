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
OUT = os.path.join(HERE, "iw5_ammo.c")

def find_strings(targets):
    res = {}
    for s in idautils.Strings():
        sv = str(s)
        sl = sv.lower()
        for t in targets:
            if sl == t.lower():
                res.setdefault(sv, []).append(s.ea)
    return res

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()

    lines = []
    targets = [
        "clipSize", "startAmmo", "maxAmmo", "dropAmmoMin", "dropAmmoMax",
        "sharedAmmoCap", "ammoCountClip",
        "givestartammo", "givemaxammo", "giveweapon",
        "setweaponammoclip", "setweaponammostock",
        "getweaponammoclip", "getweaponammostock",
        "getfractionstartammo", "getfractionmaxammo",
        "perk_extraammo", "specialty_extraammo",
        "weaponDef", "G_GivePlayerWeapon", "Add_Ammo",
    ]
    found = find_strings(targets)
    lines.append("// === STRINGS & XREFS ===")
    gsc_handlers = set()
    field_offsets = {}
    for sv, eas in sorted(found.items()):
        for ea in eas:
            lines.append(f"// STR {hex(ea)}: {sv!r}")
            for xr in idautils.XrefsTo(ea):
                f = ida_funcs.get_func(xr.frm)
                if f:
                    lines.append(f"//   CODE XREF {hex(xr.frm)} in {hex(f.start_ea)}")
                else:
                    # Check if data table (GSC method or WeaponDef field table)
                    val_next = ida_bytes.get_dword(xr.frm + 4)
                    val_next2 = ida_bytes.get_dword(xr.frm + 8)
                    lines.append(f"//   DATA XREF {hex(xr.frm)}: +4={hex(val_next)}, +8={hex(val_next2)}")
                    # If GSC method entry: name, func, ...
                    if ida_funcs.get_func(val_next):
                        gsc_handlers.add((sv, val_next))
                    # If WeaponDef field table entry: name, offset, type
                    if 0 < val_next < 0x1000 and val_next2 < 0x40:
                        field_offsets[sv] = val_next

    lines.append(f"\n// GSC handlers: {[(n, hex(a)) for n, a in sorted(gsc_handlers)]}")
    lines.append(f"// Field offsets: { {k: f'{v} (0x{v:x})' for k, v in sorted(field_offsets.items())} }")

    # Find callers/callees of GSC handlers and functions referencing clipSize/startAmmo/maxAmmo offsets
    target_funcs = set(a for _, a in gsc_handlers)

    # Also scan .text for exact displacements of startAmmo / maxAmmo / clipSize if found
    disps = set(field_offsets.values())
    if disps:
        lines.append("\n// === DISPLACEMENT REFS IN .text ===")
        seg = idaapi.get_segm_by_name(".text")
        cur = seg.start_ea
        disp_funcs = {}
        while cur < seg.end_ea:
            insn = idaapi.insn_t()
            sz = idaapi.decode_insn(insn, cur)
            if sz <= 0:
                cur += 1
                continue
            for op in insn.ops:
                if op.type == idaapi.o_void:
                    break
                if op.type in (idaapi.o_displ, idaapi.o_phrase) and op.addr in disps:
                    f = ida_funcs.get_func(cur)
                    if f:
                        disp_funcs.setdefault(f.start_ea, set()).add((op.addr, cur))
            cur += sz
        for fea, hits in sorted(disp_funcs.items()):
            # Filter functions that are small getters or have multiple hits or reasonable size
            lines.append(f"// func {hex(fea)}: {[(hex(o), hex(c)) for o, c in sorted(hits)]}")
            if len(hits) >= 2 or ida_funcs.get_func(fea).size() < 0x200:
                target_funcs.add(fea)

    # Decompile GSC handlers and top candidate functions (plus first level callees)
    seen = set()
    to_decompile = sorted(target_funcs)
    extra_callees = set()
    lines.append("\n// === DECOMPILATION (PRIMARY) ===")
    for fea in to_decompile[:35]:
        if fea in seen:
            continue
        seen.add(fea)
        f = ida_funcs.get_func(fea)
        if not f:
            continue
        lines.append(f"\n// sub_{fea:X} @ {hex(f.start_ea)} - {hex(f.end_ea)}")
        try:
            cfunc = ida_hexrays.decompile(f)
            lines.append(str(cfunc))
        except Exception as e:
            lines.append(f"// ERR: {e}")
        # collect callees if this was a GSC handler
        if any(fea == a for _, a in gsc_handlers):
            for ea in idautils.FuncItems(f.start_ea):
                for xr in idautils.XrefsFrom(ea, 0):
                    if xr.type in (idaapi.fl_CF, idaapi.fl_CN):
                        cf = ida_funcs.get_func(xr.to)
                        if cf and cf.start_ea not in seen:
                            extra_callees.add(cf.start_ea)

    lines.append("\n// === DECOMPILATION (GSC CALLEES) ===")
    for fea in sorted(extra_callees)[:20]:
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
    print(f"Wrote iw5_ammo.c ({len(seen)} funcs)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
