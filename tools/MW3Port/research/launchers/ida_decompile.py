"""Headless IDA Pro 9.3 + Hex-Rays decompiler helper for iw5mp.exe and t6mp.exe."""
import argparse
import os
import sys

import idapro  # noqa: E402
import ida_auto
import ida_funcs
import ida_hexrays
import ida_idaapi
import ida_lines
import ida_name
import idautils
import idc


def ensure_func(ea):
    f = ida_funcs.get_func(ea)
    if f:
        return f
    # Try to walk back to standard prologue after int3/nop padding
    cur = ea
    for _ in range(0x2000):
        b = idc.get_wide_byte(cur)
        prev = idc.get_wide_byte(cur - 1)
        if prev in (0xCC, 0x90) and b in (0x55, 0x53, 0x56, 0x57, 0x83, 0x81, 0x8B, 0xA1, 0xD9, 0xF3):
            if ida_funcs.add_func(cur):
                f = ida_funcs.get_func(cur)
                if f and f.start_ea <= ea < f.end_ea:
                    return f
        cur -= 1
    return ida_funcs.get_func(ea)


def decompile_fn(ea):
    f = ensure_func(ea)
    if not f:
        return f"// Failed to find/create function at 0x{ea:08x}\n", None
    try:
        cfunc = ida_hexrays.decompile(f.start_ea)
    except Exception as e:
        return f"// Hex-Rays error at 0x{f.start_ea:08x}: {e}\n", f
    if not cfunc:
        return f"// Hex-Rays returned None at 0x{f.start_ea:08x}\n", f
    name = ida_name.get_name(f.start_ea) or f"sub_{f.start_ea:08x}"
    lines = [f"// Function {name} [0x{f.start_ea:08x} - 0x{f.end_ea:08x}] (queried 0x{ea:08x})"]
    for sl in cfunc.get_pseudocode():
        lines.append(ida_lines.tag_remove(sl.line))
    return "\n".join(lines) + "\n", f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("addrs", nargs="+", help="Hex addresses")
    ap.add_argument("--out", required=True)
    ap.add_argument("--callees", action="store_true", help="Also decompile direct callees inside first-level functions")
    ap.add_argument("--callers", action="store_true", help="Print callers of each function")
    args = ap.parse_args()

    print(f"[*] Opening {args.binary} ...")
    idapro.open_database(args.binary, run_auto_analysis=True)
    ida_auto.auto_wait()
    if not ida_hexrays.init_hexrays_plugin():
        print("[!] Hex-Rays not available!")
        idapro.close_database(save=False)
        sys.exit(1)

    out_chunks = []
    seen_funcs = set()
    callee_eas = []

    for a in args.addrs:
        ea = int(a, 16)
        code, f = decompile_fn(ea)
        key = f.start_ea if f else ea
        if key not in seen_funcs:
            seen_funcs.add(key)
            if f and args.callers:
                callers = [hex(x) for x in idautils.CodeRefsTo(f.start_ea, 0)]
                out_chunks.append(f"// Callers of 0x{f.start_ea:08x}: {callers[:20]}\n")
            out_chunks.append(code)
            out_chunks.append("\n" + "=" * 80 + "\n")
            if f and args.callees:
                for insn_ea in idautils.FuncItems(f.start_ea):
                    if idc.print_insn_mnem(insn_ea) == "call":
                        tgt = idc.get_operand_value(insn_ea, 0)
                        tf = ida_funcs.get_func(tgt)
                        if tf and tf.start_ea not in seen_funcs:
                            callee_eas.append(tf.start_ea)

    if args.callees and callee_eas:
        out_chunks.append("\n// ==================== CALLEES ====================\n")
        for cea in callee_eas:
            if cea in seen_funcs:
                continue
            seen_funcs.add(cea)
            code, _ = decompile_fn(cea)
            out_chunks.append(code)
            out_chunks.append("\n" + "-" * 80 + "\n")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fp:
        fp.writelines(out_chunks)
    print(f"[+] Wrote {args.out} ({len(seen_funcs)} functions)")
    idapro.close_database(save=True)


if __name__ == "__main__":
    main()
