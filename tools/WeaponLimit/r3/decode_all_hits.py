#!/usr/bin/env python3
"""Use Kuna disassemble on every hit in raw_u32_hits.json to decode the exact instruction,
containing function, read/write semantics, and file offset of the immediate/disp."""

import json
import os
import struct
import subprocess
import sys

_TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import paths

EXE = r"games\t6mp.exe"
KUNA = paths.KUNA


class PE:
    def __init__(self, path):
        with open(path, "rb") as f:
            self.data = f.read()
        e_lfanew = struct.unpack_from("<I", self.data, 0x3C)[0]
        num_sec = struct.unpack_from("<H", self.data, e_lfanew + 6)[0]
        opt_sz = struct.unpack_from("<H", self.data, e_lfanew + 20)[0]
        opt_off = e_lfanew + 24
        self.image_base = struct.unpack_from("<I", self.data, opt_off + 28)[0]
        sec_off = opt_off + opt_sz
        self.sections = []
        for i in range(num_sec):
            o = sec_off + i * 40
            name = self.data[o : o + 8].split(b"\x00", 1)[0].decode("ascii", "replace")
            vsz, va, rsize, roff = struct.unpack_from("<IIII", self.data, o + 8)
            self.sections.append((name, self.image_base + va, vsz, roff, rsize))

    def va_to_off(self, va):
        for name, sva, vsz, roff, rsize in self.sections:
            span = max(vsz, rsize)
            if sva <= va < sva + span:
                off = roff + (va - sva)
                if off < roff + rsize:
                    return off
                return None
        return None


def find_cc_start(pe, va):
    t_off = None
    for name, sva, vsz, roff, rsize in pe.sections:
        if name == ".text":
            t_off = roff
            t_va = sva
            break
    off = pe.va_to_off(va)
    cur = off
    while cur > t_off + 2:
        if pe.data[cur - 1] == 0xCC and pe.data[cur - 2] == 0xCC:
            return t_va + (cur - t_off)
        cur -= 1
    return t_va


def kuna_disasm_func(va, bytes_len=0x800):
    cmd = [KUNA, "disassemble", EXE, f"0x{va:08X}", "--addr", "--bytes", str(bytes_len), "--json"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        return None
    # Kuna may print note lines before JSON
    txt = res.stdout
    idx = txt.find("{")
    if idx == -1:
        return None
    return json.loads(txt[idx:])


def main():
    pe = PE(EXE)
    with open(r"_modtools\WeaponLimit\r3\raw_u32_hits.json", "r", encoding="utf-8") as f:
        hits = json.load(f)

    # Group hits by CC-bounded function start (and also check fallback if a function > 0x800 bytes)
    groups = {}
    for h in hits:
        cc_va = find_cc_start(pe, h["va"])
        groups.setdefault(cc_va, []).append(h)

    print(f"Unique CC-bounded functions: {len(groups)}")
    decoded = []
    for cc_va in sorted(groups.keys()):
        ghits = groups[cc_va]
        max_va = max(h["va"] for h in ghits)
        span = max(0x200, (max_va - cc_va) + 0x80)
        # Disassemble from max(cc_va, min_va - 0x40) if span > 0x2000
        start_va = cc_va
        if span > 0x2000:
            # Disassemble around each hit individually
            for h in ghits:
                s_va = max(cc_va, h["va"] - 0x40)
                j = kuna_disasm_func(s_va, 0x80)
                insns = j.get("instructions", []) if j else []
                matched = None
                for ins in insns:
                    iva = ins["address"]
                    ilen = ins["size"]
                    if iva <= h["va"] < iva + ilen:
                        matched = ins
                        break
                decoded.append({
                    "hit": h,
                    "cc_func_va": cc_va,
                    "insn": matched,
                })
        else:
            j = kuna_disasm_func(start_va, span)
            insns = j.get("instructions", []) if j else []
            for h in ghits:
                matched = None
                for ins in insns:
                    iva = ins["address"]
                    ilen = ins["size"]
                    if iva <= h["va"] < iva + ilen:
                        matched = ins
                        break
                if matched is None:
                    # fallback close window
                    j2 = kuna_disasm_func(max(cc_va, h["va"] - 0x20), 0x40)
                    for ins in (j2.get("instructions", []) if j2 else []):
                        if ins["address"] <= h["va"] < ins["address"] + ins["size"]:
                            matched = ins
                            break
                decoded.append({
                    "hit": h,
                    "cc_func_va": cc_va,
                    "insn": matched,
                })

    with open(r"_modtools\WeaponLimit\r3\decoded_hits.json", "w", encoding="utf-8") as f:
        json.dump(decoded, f, indent=2)

    for d in decoded:
        h = d["hit"]
        ins = d["insn"]
        if ins:
            print(f"0x{ins['address']:08X} (fn 0x{d['cc_func_va']:08X}) | {ins['mnemonic']:6s} {ins['operands']:36s} | const=0x{h['val']:08X} @file_off=0x{h['off']:06X} | bytes={ins['bytes']}")
        else:
            print(f"UNDECODED va=0x{h['va']:08X} (fn 0x{d['cc_func_va']:08X}) const=0x{h['val']:08X} @file_off=0x{h['off']:06X}")


if __name__ == "__main__":
    main()
