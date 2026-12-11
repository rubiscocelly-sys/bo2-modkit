#!/usr/bin/env python3
"""Read-only scanner for t6mp.exe references to 0x0324A140..0x0324AE50 and netfields."""

import json
import os
import struct
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_AC_READ, X86_AC_WRITE

EXE = r"games\t6mp.exe"
RANGE_START = 0x0324A140
RANGE_END   = 0x0324AE50


def va_to_off(pe, va):
    rva = va - pe.OPTIONAL_HEADER.ImageBase
    for sec in pe.sections:
        start = sec.VirtualAddress
        end = start + max(sec.Misc_VirtualSize, sec.SizeOfRawData)
        if start <= rva < end:
            off = sec.PointerToRawData + (rva - start)
            if off < sec.PointerToRawData + sec.SizeOfRawData:
                return off
    return None


def off_to_va(pe, off):
    for sec in pe.sections:
        start = sec.PointerToRawData
        end = start + sec.SizeOfRawData
        if start <= off < end:
            return pe.OPTIONAL_HEADER.ImageBase + sec.VirtualAddress + (off - start)
    return None


def find_func_start_cc(data, text_off, insn_off):
    cur = insn_off
    while cur > text_off + 2:
        if data[cur - 1] == 0xCC and data[cur - 2] == 0xCC:
            return cur
        cur -= 1
    return text_off


def main():
    pe = pefile.PE(EXE, fast_load=True)
    with open(EXE, "rb") as f:
        data = f.read()

    image_base = pe.OPTIONAL_HEADER.ImageBase
    print(f"ImageBase: 0x{image_base:08X}, FileSize: {len(data)}")
    for sec in pe.sections:
        name = sec.Name.rstrip(b"\x00").decode("ascii", "replace")
        print(f"  Section {name:8s} VA=0x{image_base+sec.VirtualAddress:08X} VSize=0x{sec.Misc_VirtualSize:X} RawOff=0x{sec.PointerToRawData:X} RawSize=0x{sec.SizeOfRawData:X}")

    # 1. Byte scan across ENTIRE file for u32 in [RANGE_START, RANGE_END]
    raw_hits = []
    mv = memoryview(data)
    for off in range(0, len(data) - 3):
        val = struct.unpack_from("<I", mv, off)[0]
        if RANGE_START <= val <= RANGE_END:
            va = off_to_va(pe, off)
            raw_hits.append((off, va, val))
    print(f"\nTotal raw u32 hits in [0x{RANGE_START:08X}..0x{RANGE_END:08X}]: {len(raw_hits)}")
    for off, va, val in raw_hits:
        sec_name = "?"
        for sec in pe.sections:
            if sec.PointerToRawData <= off < sec.PointerToRawData + sec.SizeOfRawData:
                sec_name = sec.Name.rstrip(b"\x00").decode("ascii", "replace")
                break
        if sec_name != ".text":
            print(f"  NON-.text hit: sec={sec_name} off=0x{off:X} va=0x{va:08X} val=0x{val:08X}")

    # 2. Full Capstone disassembly of .text (both linear sweep and targeted decode around hits)
    text_sec = None
    for sec in pe.sections:
        if sec.Name.rstrip(b"\x00") == b".text":
            text_sec = sec
            break
    t_off = text_sec.PointerToRawData
    t_rsize = text_sec.SizeOfRawData
    t_va = image_base + text_sec.VirtualAddress
    t_bytes = data[t_off : t_off + t_rsize]

    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    md.skipdata = True

    insn_hits = []
    # Linear sweep with skipdata
    for insn in md.disasm(t_bytes, t_va):
        if insn.id == 0:
            continue
        # Check if any operand has imm or mem.disp in range, or raw bytes match
        matched_vals = []
        for op in insn.operands:
            if op.type == X86_OP_IMM and RANGE_START <= (op.imm & 0xFFFFFFFF) <= RANGE_END:
                matched_vals.append(("imm", op.imm & 0xFFFFFFFF, op.access))
            elif op.type == X86_OP_MEM and RANGE_START <= (op.mem.disp & 0xFFFFFFFF) <= RANGE_END:
                matched_vals.append(("mem", op.mem.disp & 0xFFFFFFFF, op.access))
        if matched_vals:
            ioff = t_off + (insn.address - t_va)
            # Find exact file offset of the 4-byte constant inside insn.bytes
            b = bytes(insn.bytes)
            const_offs = []
            for kind, val, acc in matched_vals:
                packed = struct.pack("<I", val)
                pos = b.find(packed)
                const_offs.append((kind, val, acc, ioff + pos if pos != -1 else None))
            cc_off = find_func_start_cc(data, t_off, ioff)
            cc_va = t_va + (cc_off - t_off)
            insn_hits.append({
                "insn_va": insn.address,
                "insn_off": ioff,
                "func_cc_va": cc_va,
                "mnemonic": insn.mnemonic,
                "op_str": insn.op_str,
                "bytes": b.hex(),
                "matches": const_offs,
            })

    print(f"\nCapstone linear sweep instruction hits: {len(insn_hits)}")
    # Compare with raw hits in .text
    matched_raw_offs = set()
    for h in insn_hits:
        for _, _, _, coff in h["matches"]:
            if coff is not None:
                matched_raw_offs.add(coff)
    unmatched_text_raw = [
        (off, va, val) for off, va, val in raw_hits
        if t_off <= off < t_off + t_rsize and off not in matched_raw_offs
    ]
    print(f"Unmatched raw .text hits: {len(unmatched_text_raw)}")
    for off, va, val in unmatched_text_raw:
        # Try disassembling starting from -15..0 bytes before off
        ctx_start = max(t_off, off - 16)
        ctx_va = t_va + (ctx_start - t_off)
        ctx_bytes = data[ctx_start : min(len(data), off + 16)]
        print(f"  UNMATCHED raw: off=0x{off:X} va=0x{va:08X} val=0x{val:08X}")
        for d in range(1, 10):
            s = off - d
            if s < t_off:
                continue
            insns = list(md.disasm(data[s : off + 8], t_va + (s - t_off)))
            if insns and insns[0].address <= va < insns[0].address + insns[0].size:
                print(f"    candidate (-{d}): 0x{insns[0].address:08X}: {insns[0].mnemonic} {insns[0].op_str} [{bytes(insns[0].bytes).hex()}]")

    out_path = r"_modtools\WeaponLimit\r3\scan_r3_refs.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({
            "raw_hits": [{"off": o, "va": v, "val": val} for o, v, val in raw_hits],
            "insn_hits": insn_hits,
            "unmatched_text_raw": [{"off": o, "va": v, "val": val} for o, v, val in unmatched_text_raw],
        }, f, indent=2)
    print(f"Saved to {out_path}")

    # Print summary grouped by target value
    print("\n=== Hits in 0x0324A140..0x0324AD5F ===")
    for h in insn_hits:
        vals = [m[1] for m in h["matches"]]
        if any(v <= 0x0324AD5F for v in vals):
            m_str = ", ".join(f"{k}:0x{v:08X}@off=0x{co:X}(acc={acc})" for k, v, acc, co in h["matches"])
            print(f"  0x{h['insn_va']:08X} (fn~0x{h['func_cc_va']:08X}): {h['mnemonic']} {h['op_str']:42s} | {m_str}")

    print("\n=== Hits in 0x0324AD60..0x0324AE50 ===")
    for h in insn_hits:
        vals = [m[1] for m in h["matches"]]
        if any(v >= 0x0324AD60 for v in vals):
            m_str = ", ".join(f"{k}:0x{v:08X}@off=0x{co:X}(acc={acc})" for k, v, acc, co in h["matches"])
            print(f"  0x{h['insn_va']:08X} (fn~0x{h['func_cc_va']:08X}): {h['mnemonic']} {h['op_str']:42s} | {m_str}")


if __name__ == "__main__":
    main()
