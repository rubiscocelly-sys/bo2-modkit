#!/usr/bin/env python3
"""Verify the 27 disp32 VAs for 0x0324A158, 0x0324A558, 0x0324A958 against games\\t6mp.exe
using PE section headers and Kuna decoded instruction boundaries."""

import json
import struct

EXE = r"games\t6mp.exe"
with open(EXE, "rb") as f:
    data = f.read()

e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
num_sec = struct.unpack_from("<H", data, e_lfanew + 6)[0]
opt_sz = struct.unpack_from("<H", data, e_lfanew + 20)[0]
opt_off = e_lfanew + 24
ib = struct.unpack_from("<I", data, opt_off + 28)[0]
sec_off = opt_off + opt_sz
secs = []
for i in range(num_sec):
    o = sec_off + i * 40
    name = data[o : o + 8].split(b"\x00", 1)[0].decode("ascii", "replace")
    vsz, va, rsize, roff = struct.unpack_from("<IIII", data, o + 8)
    secs.append((name, ib + va, vsz, roff, rsize))
    if name == ".text":
        t_va, t_off, t_rsize = ib + va, roff, rsize
        print(f".text: ImageBase=0x{ib:08X}, VirtualAddress=0x{va:08X} (VA=0x{t_va:08X}), PointerToRawData=0x{t_off:06X}, VA-off delta=0x{t_va - t_off:08X}")

def off2va(off):
    for name, sva, vsz, roff, rsize in secs:
        if roff <= off < roff + rsize:
            return sva + (off - roff)
    return None

def va2off(va):
    for name, sva, vsz, roff, rsize in secs:
        if sva <= va < sva + max(vsz, rsize):
            off = roff + (va - sva)
            if off < roff + rsize:
                return off
    return None

with open(r"_modtools\WeaponLimit\r3\decoded_hits.json", "r", encoding="utf-8") as f:
    decoded = json.load(f)

tables = [
    (0x0324A158, "SHCAP_TABLE_REFS", "sharedAmmoCap"),
    (0x0324A558, "AMMO_TABLE_REFS",  "ammo"),
    (0x0324A958, "CLIP_TABLE_REFS",  "clip"),
]

for tbase, sym, label in tables:
    items = []
    for d in decoded:
        h = d["hit"]
        if h["val"] != tbase:
            continue
        ins = d["insn"]
        assert ins is not None and ins["mnemonic"] != "CALL"
        foff = h["off"]
        cva = off2va(foff)
        assert cva == h["va"]
        assert struct.unpack_from("<I", data, foff)[0] == tbase
        assert struct.unpack_from("<I", data, va2off(cva))[0] == tbase
        # Verify cva lies inside [insn_va, insn_va + insn_size)
        assert ins["address"] <= cva <= ins["address"] + ins["size"] - 4
        items.append((cva, foff, ins["address"], f"{ins['mnemonic']} {ins['operands']}", d["cc_func_va"]))

    print(f"\n=== {label} (0x{tbase:08X}): {len(items)} refs ===")
    for cva, foff, iva, dis, fva in items:
        print(f"  0x{cva:08X}u, // off=0x{foff:06X} insn=0x{iva:08X} fn=0x{fva:08X} | {dis}")
