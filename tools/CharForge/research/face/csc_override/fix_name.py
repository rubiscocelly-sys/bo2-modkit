# -*- coding: utf-8 -*-
"""Rewrite the embedded script name in a T6 PC compiled GSC/CSC binary.

gsc-tool 1.6.2 always writes only the basename at +0x40 (e.g. "_load.csc"),
while stock patch_mp binaries store the full asset path
("clientscripts/mp/_load.csc"). This tool replaces the embedded name string
and relocates all header offsets, string-table offsets, and in-body bytecode
references while keeping cseg 4-byte alignment congruence intact.

Usage:
  python fix_name.py <input.csc> <new_name> [-o <output.csc>]
  python fix_name.py --self-test
"""

import argparse
import difflib
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

T6_MAGIC = b"\x80GSC\r\n\x00\x06"
HEADER_FMT = "<8s10I6HBBH"
HEADER_SIZE = struct.calcsize(HEADER_FMT)  # 0x40 = 64 bytes


def _cstr_end(data, off):
    end = data.find(b"\x00", off)
    if end == -1:
        raise ValueError("Unterminated string at offset 0x%x" % off)
    return end + 1


def _parse_and_relocate(data, new_name):
    if len(data) < HEADER_SIZE or data[:8] != T6_MAGIC:
        raise ValueError("Not a T6 PC compiled GSC/CSC binary")

    hdr = list(struct.unpack_from(HEADER_FMT, data, 0))
    (
        _magic,
        source_crc,
        inc_off,
        anim_off,
        cseg_off,
        strfix_off,
        exp_off,
        imp_off,
        fix_off,
        prof_off,
        cseg_sz,
        name_off,
        strfix_cnt,
        exp_cnt,
        imp_cnt,
        fix_cnt,
        prof_cnt,
        inc_cnt,
        anim_cnt,
        flags,
    ) = hdr

    if prof_cnt != 0:
        raise ValueError("Non-zero profile_count (%d) is not supported" % prof_cnt)
    if name_off < HEADER_SIZE or name_off >= inc_off:
        raise ValueError("Unexpected name_off 0x%x (inc_off=0x%x)" % (name_off, inc_off))

    old_name_end = _cstr_end(data, name_off)
    new_name_bytes = new_name.encode("ascii") + b"\x00"
    name_delta = len(new_name_bytes) - (old_name_end - name_off)

    # Collect all string pointers so we can find the true end of used strings
    # (excluding any alignment padding we may have added before inc_off).
    str_ptrs = [name_off]

    # Includes: inc_cnt x uint32 string offsets
    inc_ptrs = list(struct.unpack_from("<%dI" % inc_cnt, data, inc_off)) if inc_cnt else []
    str_ptrs.extend(inc_ptrs)

    # Exports: exp_cnt x (uint32 crc, uint32 start, uint16 name, uint8 params, uint8 flags)
    exports = []
    for i in range(exp_cnt):
        crc, start, ename, eparams, eflags = struct.unpack_from("<IIHBB", data, exp_off + 12 * i)
        exports.append((crc, start, ename, eparams, eflags))
        str_ptrs.append(ename)

    # Imports: imp_cnt x (uint16 name, uint16 ns, uint16 num_refs, uint8 params, uint8 flags + refs[])
    imports = []
    pos = imp_off
    for _ in range(imp_cnt):
        iname, ins, num_refs, iparams, iflags = struct.unpack_from("<HHHBB", data, pos)
        refs = list(struct.unpack_from("<%dI" % num_refs, data, pos + 8)) if num_refs else []
        imports.append((iname, ins, num_refs, iparams, iflags, refs))
        str_ptrs.append(iname)
        str_ptrs.append(ins)
        pos += 8 + 4 * num_refs
    if pos != anim_off:
        raise ValueError("Imports end 0x%x != animtree_offset 0x%x" % (pos, anim_off))

    # Animtrees: anim_cnt x (uint16 name, uint16 num_tree_refs, uint32 num_anim_refs + tree_refs[] + anim_refs[])
    animtrees = []
    pos = anim_off
    for _ in range(anim_cnt):
        aname, num_tree_refs, num_anim_refs = struct.unpack_from("<HHI", data, pos)
        pos += 8
        tree_refs = list(struct.unpack_from("<%dI" % num_tree_refs, data, pos)) if num_tree_refs else []
        pos += 4 * num_tree_refs
        anim_refs = []
        for _ in range(num_anim_refs):
            astr, aref = struct.unpack_from("<II", data, pos)
            anim_refs.append((astr, aref))
            str_ptrs.append(astr)
            pos += 8
        animtrees.append((aname, tree_refs, anim_refs))
        str_ptrs.append(aname)
    if pos != strfix_off:
        raise ValueError("Animtrees end 0x%x != strfix_offset 0x%x" % (pos, strfix_off))

    # Stringtable fixups: strfix_cnt x (uint16 str, uint8 num_refs, uint8 type + refs[])
    strfixes = []
    pos = strfix_off
    for _ in range(strfix_cnt):
        sptr, num_refs, stype = struct.unpack_from("<HBB", data, pos)
        refs = list(struct.unpack_from("<%dI" % num_refs, data, pos + 4)) if num_refs else []
        strfixes.append((sptr, num_refs, stype, refs))
        str_ptrs.append(sptr)
        pos += 4 + 4 * num_refs
    if pos != fix_off:
        raise ValueError("Strfix end 0x%x != fixup_offset 0x%x" % (pos, fix_off))

    # Fixups: fix_cnt x (uint32 offset, uint32 value)
    fixups = []
    pos = fix_off
    for _ in range(fix_cnt):
        foff, fval = struct.unpack_from("<II", data, pos)
        fixups.append((foff, fval))
        pos += 8
    if pos != prof_off:
        raise ValueError("Fixups end 0x%x != profile_offset 0x%x" % (pos, prof_off))

    # Validate all string pointers stay inside the string table
    used_str_end = 0
    for sp in str_ptrs:
        if sp < HEADER_SIZE or sp >= inc_off:
            raise ValueError("String pointer 0x%x outside string table [0x40, 0x%x)" % (sp, inc_off))
        if name_off < sp < old_name_end:
            raise ValueError("String pointer 0x%x points inside old name [0x%x, 0x%x)" % (sp, name_off, old_name_end))
        end = _cstr_end(data, sp)
        if end > inc_off:
            raise ValueError("String at 0x%x extends past inc_off 0x%x" % (sp, inc_off))
        if end > used_str_end:
            used_str_end = end

    def reloc_str(p):
        np = p + name_delta if p >= old_name_end else p
        if np >= 0x10000:
            raise ValueError("Relocated string pointer 0x%x exceeds uint16 range" % np)
        return np

    # Preserve cseg_off % 4 (internal bytecode 2-byte and 4-byte alignments are
    # relative to file offset 0) by padding 0..3 zero bytes before inc_off.
    new_used_str_end = used_str_end + name_delta
    pad = (inc_off - new_used_str_end) % 4
    new_inc_off = new_used_str_end + pad
    body_shift = new_inc_off - inc_off
    if body_shift % 4 != 0:
        raise AssertionError("Internal error: body_shift %d not 4-byte aligned" % body_shift)

    out = bytearray()
    # Header (written with updated offsets)
    new_hdr = (
        T6_MAGIC,
        source_crc,
        inc_off + body_shift,
        anim_off + body_shift,
        cseg_off + body_shift,
        strfix_off + body_shift,
        exp_off + body_shift,
        imp_off + body_shift,
        fix_off + body_shift,
        prof_off + body_shift,
        cseg_sz,
        reloc_str(name_off),
        strfix_cnt,
        exp_cnt,
        imp_cnt,
        fix_cnt,
        prof_cnt,
        inc_cnt,
        anim_cnt,
        flags,
    )
    out.extend(struct.pack(HEADER_FMT, *new_hdr))

    # String table
    out.extend(data[HEADER_SIZE:name_off])
    out.extend(new_name_bytes)
    out.extend(data[old_name_end:used_str_end])
    out.extend(b"\x00" * pad)
    if len(out) != inc_off + body_shift:
        raise AssertionError("String table size mismatch")

    # Includes
    for p in inc_ptrs:
        out.extend(struct.pack("<I", reloc_str(p)))

    # Gap between includes and cseg (none in stock/gsc-tool, preserved if present)
    inc_end = inc_off + 4 * inc_cnt
    if cseg_off > inc_end:
        out.extend(data[inc_end:cseg_off])

    # Code segment (cseg) + gap up to exports
    out.extend(data[cseg_off:exp_off])

    # Exports
    for crc, start, ename, eparams, eflags in exports:
        out.extend(struct.pack("<IIHBB", crc, start + body_shift, reloc_str(ename), eparams, eflags))

    # Imports
    for iname, ins, num_refs, iparams, iflags, refs in imports:
        out.extend(struct.pack("<HHHBB", reloc_str(iname), reloc_str(ins), num_refs, iparams, iflags))
        for r in refs:
            out.extend(struct.pack("<I", r + body_shift))

    # Animtrees
    for aname, tree_refs, anim_refs in animtrees:
        out.extend(struct.pack("<HHI", reloc_str(aname), len(tree_refs), len(anim_refs)))
        for r in tree_refs:
            out.extend(struct.pack("<I", r + body_shift))
        for astr, aref in anim_refs:
            out.extend(struct.pack("<II", reloc_str(astr), aref + body_shift))

    # Stringtable fixups
    for sptr, num_refs, stype, refs in strfixes:
        out.extend(struct.pack("<HBB", reloc_str(sptr), num_refs, stype))
        for r in refs:
            out.extend(struct.pack("<I", r + body_shift))

    # Fixups
    for foff, fval in fixups:
        out.extend(struct.pack("<II", foff + body_shift, fval))

    # Trailing bytes (profiles / EOF)
    if prof_off < len(data):
        out.extend(data[prof_off:])

    return bytes(out)


def rename_script(in_path, new_name, out_path=None):
    with open(in_path, "rb") as f:
        data = f.read()
    patched = _parse_and_relocate(data, new_name)
    dst = out_path or in_path
    with open(dst, "wb") as f:
        f.write(patched)
    return len(data), len(patched)


def _run_gsc_tool(gsc_tool, mode, cwd, target):
    p = subprocess.run(
        [gsc_tool, "-m", mode, "-g", "t6", "-s", "pc", "-i", "client", target],
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    out = p.stdout.decode("utf-8", errors="replace").strip()
    if p.returncode != 0:
        raise RuntimeError("gsc-tool -m %s failed:\n%s" % (mode, out))
    return out


def self_test():
    here = os.path.dirname(os.path.abspath(__file__))
    modtools = os.path.abspath(os.path.join(here, "..", "..", "..", ".."))
    gsc_tool = os.path.join(modtools, "gsc-tool", "gsc-tool.exe")
    dumps_mp = os.path.join(modtools, "dumps", "patch_mp", "clientscripts", "mp")

    # 1. Round-trip tests on stock binaries (shorter, longer, and back -> exact bytes)
    stock_cases = [
        ("_load.csc", "clientscripts/mp/_load.csc", "_load.csc"),
        ("_load.csc", "clientscripts/mp/_load.csc", "clientscripts/mp/very_long_test_script_name_override.csc"),
        ("mp_nuketown_2020.csc", "clientscripts/mp/mp_nuketown_2020.csc", "nuke.csc"),
        ("_ai_tank.csc", "clientscripts/mp/_ai_tank.csc", "clientscripts/mp/_ai_tank_renamed_longer.csc"),
        ("_destructible.csc", "clientscripts/mp/_destructible.csc", "d.csc"),
    ]
    for fn, orig_name, alt_name in stock_cases:
        orig_bytes = open(os.path.join(dumps_mp, fn), "rb").read()
        step1 = _parse_and_relocate(orig_bytes, alt_name)
        step2 = _parse_and_relocate(step1, orig_name)
        if step2 != orig_bytes:
            raise AssertionError("Round-trip byte mismatch for %s via %s" % (fn, alt_name))
        print("PASS round-trip:", fn, "->", alt_name, "(len %d -> %d -> %d)" % (len(orig_bytes), len(step1), len(step2)))

    # 2. Decompile & disassemble equivalence on our compiled _load.csc
    compiled_load = os.path.join(here, "build", "compiled", "t6", "_load.csc")
    if not os.path.isfile(compiled_load):
        raise FileNotFoundError("Compiled binary not found: %s" % compiled_load)

    orig_bin = open(compiled_load, "rb").read()
    patched_bin = _parse_and_relocate(orig_bin, "clientscripts/mp/_load.csc")
    name_off = struct.unpack_from("<H", patched_bin, 0x30)[0]
    emb_end = patched_bin.find(b"\x00", name_off)
    emb_name = patched_bin[name_off:emb_end].decode("ascii")
    if emb_name != "clientscripts/mp/_load.csc":
        raise AssertionError("Embedded name mismatch: %r" % emb_name)

    tmp = tempfile.mkdtemp(dir=os.path.join(here, "build"))
    try:
        before_p = os.path.join(tmp, "before.csc")
        after_p = os.path.join(tmp, "after.csc")
        open(before_p, "wb").write(orig_bin)
        open(after_p, "wb").write(patched_bin)

        _run_gsc_tool(gsc_tool, "decomp", tmp, "before.csc")
        _run_gsc_tool(gsc_tool, "decomp", tmp, "after.csc")
        dec_before = open(os.path.join(tmp, "decompiled", "t6", "before.csc"), "r", encoding="utf-8").readlines()
        dec_after = open(os.path.join(tmp, "decompiled", "t6", "after.csc"), "r", encoding="utf-8").readlines()
        dec_diff = list(difflib.unified_diff(dec_before, dec_after, fromfile="before", tofile="after"))
        if dec_diff:
            raise AssertionError("Decompile mismatch:\n" + "".join(dec_diff))
        print("PASS decomp match: 0 diff lines (%d source lines)" % len(dec_after))

        _run_gsc_tool(gsc_tool, "disasm", tmp, "before.csc")
        _run_gsc_tool(gsc_tool, "disasm", tmp, "after.csc")
        asm_before = open(os.path.join(tmp, "disassembled", "t6", "before.cscasm"), "r", encoding="utf-8").readlines()
        asm_after = open(os.path.join(tmp, "disassembled", "t6", "after.cscasm"), "r", encoding="utf-8").readlines()

        # Normalize only the embedded script name line and loc_XXXX hex file offsets
        def norm_asm(lines):
            out = []
            for ln in lines:
                if ln.startswith("name "):
                    out.append("name <SCRIPT>\n")
                else:
                    out.append(re.sub(r"loc_[0-9A-Fa-f]+", "loc_X", ln))
            return out

        asm_diff = list(difflib.unified_diff(norm_asm(asm_before), norm_asm(asm_after), fromfile="before", tofile="after"))
        if asm_diff:
            raise AssertionError("Disassembly mismatch:\n" + "".join(asm_diff))
        if asm_before[2] != "name _load.csc\n" or asm_after[2] != "name clientscripts/mp/_load.csc\n":
            raise AssertionError("Unexpected asm name lines: %r vs %r" % (asm_before[2], asm_after[2]))
        print("PASS disasm match: name %r -> %r, 0 normalized instruction diffs (%d lines)" % (
            asm_before[2].strip(), asm_after[2].strip(), len(asm_after)
        ))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("ALL SELF-TESTS PASSED")


def main(argv):
    parser = argparse.ArgumentParser(description="Rewrite embedded script name in T6 PC compiled GSC/CSC")
    parser.add_argument("input", nargs="?", help="Input compiled .gsc/.csc file")
    parser.add_argument("name", nargs="?", help="New embedded name (e.g. clientscripts/mp/_load.csc)")
    parser.add_argument("-o", "--output", help="Output file path (default: overwrite input)")
    parser.add_argument("--self-test", action="store_true", help="Run round-trip and gsc-tool verification")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0
    if not args.input or not args.name:
        parser.error("Provide <input> and <name>, or --self-test")
    old_sz, new_sz = rename_script(args.input, args.name, args.output)
    print("OK: %s -> %r (%d -> %d bytes)" % (args.output or args.input, args.name, old_sz, new_sz))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
