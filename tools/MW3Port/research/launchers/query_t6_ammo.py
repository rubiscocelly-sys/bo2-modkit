import idapro
import ida_funcs
import ida_hexrays
import ida_bytes
import ida_name
import idautils
import idaapi

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
import paths

DB = os.path.join(paths.REA_PROJ, "t6mp.exe")
OUT = os.path.join(HERE, "t6_ammo.c")

def main():
    idapro.open_database(DB, True)
    idaapi.auto_wait()
    ida_hexrays.init_hexrays_plugin()

    lines = []

    # 1. Extract WeaponVariantDef offsets from 0x0104c734 for ammo fields
    lines.append("// === T6 WEAPON FIELD TABLE AMMO ENTRIES ===")
    ea = 0x0104C734
    ammo_fields = {}
    for i in range(1040):
        ptr = ida_bytes.get_dword(ea)
        off = ida_bytes.get_dword(ea + 4)
        ftype = ida_bytes.get_dword(ea + 8)
        if ptr == 0 or ptr == 0xFFFFFFFF:
            break
        name = ida_bytes.get_strlit_contents(ptr, -1, idaapi.STRTYPE_C)
        if name:
            ns = name.decode("latin1", errors="replace")
            if any(k in ns.lower() for k in ("ammo", "clip", "reload", "perk", "max")):
                lines.append(f"// [{i}] {ns}: VariantOff={off} (0x{off:x}), DefOff={off-716} (0x{off-716:x}), type=0x{ftype:x}")
                ammo_fields[ns] = (off, off - 716)
        ea += 12

    # 2. Find GSC ammo / giveweapon strings & handlers
    targets = {
        "givestartammo", "givemaxammo", "giveweapon",
        "setweaponammoclip", "setweaponammostock",
        "getweaponammoclip", "getweaponammostock",
        "getfractionstartammo", "getfractionmaxammo",
        "specialty_extraammo", "perk_extraammo",
        "add_ammo", "g_giveplayerweapon",
    }
    gsc_handlers = set()
    lines.append("\n// === STRINGS & GSC HANDLERS ===")
    for s in idautils.Strings():
        sv = str(s)
        sl = sv.lower()
        if sl in targets or "startammo" in sl or "maxammo" in sl or "extraammo" in sl or "ammoclip" in sl or "ammostock" in sl:
            lines.append(f"// STR {hex(s.ea)}: {sv!r}")
            for xr in idautils.XrefsTo(s.ea):
                f = ida_funcs.get_func(xr.frm)
                if f:
                    lines.append(f"//   CODE XREF {hex(xr.frm)} in {hex(f.start_ea)}")
                    gsc_handlers.add((sv, f.start_ea))
                else:
                    v1 = ida_bytes.get_dword(xr.frm + 4)
                    v2 = ida_bytes.get_dword(xr.frm + 8)
                    lines.append(f"//   DATA XREF {hex(xr.frm)}: +4={hex(v1)}, +8={hex(v2)}")
                    if ida_funcs.get_func(v1):
                        gsc_handlers.add((sv, v1))
                    elif ida_funcs.get_func(v2):
                        gsc_handlers.add((sv, v2))

    # 3. Scan .text for specific WeaponDef/VariantDef ammo offsets if known
    target_disps = set()
    for k in ("clipSize", "startAmmo", "maxAmmo", "dropAmmoMin", "dropAmmoMax", "sharedAmmoCap", "ammoCountClip"):
        if k in ammo_fields:
            target_disps.add(ammo_fields[k][0])
            target_disps.add(ammo_fields[k][1])
    lines.append(f"\n// Target displacements: {[hex(x) for x in sorted(target_disps)]}")

    disp_funcs = {}
    seg = idaapi.get_segm_by_name(".text")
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
                if f:
                    disp_funcs.setdefault(f.start_ea, set()).add((op.addr, cur))
        cur += sz

    lines.append("\n// === FUNCTIONS REFERENCING AMMO OFFSETS ===")
    cand_funcs = set(a for _, a in gsc_handlers)
    for fea, hits in sorted(disp_funcs.items()):
        lines.append(f"// func {hex(fea)} (size={ida_funcs.get_func(fea).size()}): {[(hex(o), hex(c)) for o, c in sorted(hits)]}")
        if len(hits) >= 2 or ida_funcs.get_func(fea).size() <= 0x260:
            cand_funcs.add(fea)

    seen = set()
    extra_callees = set()
    lines.append("\n// === DECOMPILATION (PRIMARY) ===")
    for fea in sorted(cand_funcs)[:40]:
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
        if any(fea == a for _, a in gsc_handlers):
            for ea in idautils.FuncItems(f.start_ea):
                for xr in idautils.XrefsFrom(ea, 0):
                    if xr.type in (idaapi.fl_CF, idaapi.fl_CN):
                        cf = ida_funcs.get_func(xr.to)
                        if cf and cf.start_ea not in seen:
                            extra_callees.add(cf.start_ea)

    lines.append("\n// === DECOMPILATION (GSC CALLEES) ===")
    for fea in sorted(extra_callees)[:25]:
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
    print(f"Wrote t6_ammo.c ({len(seen)} funcs)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
