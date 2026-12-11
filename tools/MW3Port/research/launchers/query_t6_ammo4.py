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
OUT = os.path.join(HERE, "t6_ammo4.c")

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

    # 1. Dump perk table around 0x010496E0
    lines.append("// === PERK TABLE off_10496E0 ===")
    for i in range(64):
        ea = 0x010496E0 + i * 4
        ptr = ida_bytes.get_dword(ea)
        s = idc.get_strlit_contents(ptr, -1, idc.STRTYPE_C) if 0x400000 < ptr < 0x1800000 else None
        if s is not None:
            lines.append(f"// idx {i:2d} @ {ea:#x} -> {ptr:#x} {s}")

    # 2. Inspect GSC table around 0x00C72500..0x00C72B00
    lines.append("\n// === GSC TABLE around 0x00C72500..0x00C72B00 ===")
    extra_decomps = set()
    for ea in range(0x00C72500, 0x00C72B00, 4):
        val = ida_bytes.get_dword(ea)
        s = idc.get_strlit_contents(val, -1, idc.STRTYPE_C) if 0x400000 < val < 0x1800000 else None
        if s and any(k in s.lower() for k in (b"give", b"ammo", b"weapon", b"clip", b"take")):
            fn = ida_bytes.get_dword(ea + 4)
            lines.append(f"// {ea:#x}: str={s} fn={fn:#x} ({ida_name.get_name(fn)}) +8={ida_bytes.get_dword(ea+8):#x}")
            if ida_funcs.get_func(fn):
                extra_decomps.add(fn)

    # 3. Search Strings for givestartammo / givemaxammo / extraammo / scavenger / perk_scavenger
    lines.append("\n// === STRING MATCHES ===")
    for s in idautils.Strings():
        sv = str(s)
        sl = sv.lower()
        if any(k in sl for k in ("givestartammo", "givemaxammo", "extraammo", "scavenger", "weaponammo", "startammo", "maxammo")):
            lines.append(f"// STR {s.ea:#x}: {sv!r}")
            for frm, fstart, fname, tp in callers(s.ea):
                lines.append(f"//   xref {frm:#x} ({fname} @ {fstart:#x}) type={tp}")
                if fstart:
                    extra_decomps.add(fstart)
                else:
                    # Also print surrounding table entries if in data
                    for off in (-4, 0, 4, 8):
                        lines.append(f"//     [{frm+off:#x}] = {ida_bytes.get_dword(frm+off):#x}")

    # 4. Callers of key ammo functions
    key_funcs = [
        0x00821EC0, 0x00821D90, 0x0067AE70, 0x00574AC0, 0x004CD3F0,
        0x005B4410, 0x005E9AD0, 0x006BF780, 0x00482320, 0x006D88A0
    ]
    lines.append("\n// === CALLERS OF KEY AMMO FUNCTIONS ===")
    for fn in key_funcs:
        cs = callers(fn)
        lines.append(f"// Callers of {fn:#x} ({ida_name.get_name(fn)}) [{len(cs)}]:")
        for frm, fstart, fname, tp in cs[:40]:
            lines.append(f"//   {frm:#x} in {fname} ({fstart:#x})")
            if fn in (0x00821EC0, 0x00821D90, 0x00574AC0, 0x004CD3F0) and fstart:
                extra_decomps.add(fstart)

    # 5. Specific targets
    targets = [
        0x005E9AD0, 0x006BF780, 0x00482320, 0x006D88A0, 0x0066DDD0,
        0x005C2470, 0x0050BF20, 0x00830770, 0x00649A10, 0x0057A650,
        0x005F3DA0, 0x0040C280, 0x0047ED20, 0x005B5DE0
    ]
    for t in targets:
        extra_decomps.add(t)

    lines.append("\n// === DECOMPILATIONS ===")
    for ea in sorted(extra_decomps):
        lines.append(decomp(ea))

    with open(OUT, "w", encoding="utf-8") as fp:
        fp.write("\n".join(lines))
    print(f"Wrote {OUT} ({len(lines)} lines)")
    idapro.close_database(False)

if __name__ == "__main__":
    main()
