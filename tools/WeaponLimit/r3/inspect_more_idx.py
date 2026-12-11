#!/usr/bin/env python3
"""Scan t6mp.exe for any references to 0x0324AE00..0x0324C000 and check remaining
functions from find_index_uses.py (0x499010, 0x4a40a0, 0x68c950, 0x66a9d0, 0x529ac0, 0x5ac060)."""

import json, struct

EXE = r"games\t6mp.exe"
with open(EXE, "rb") as f:
    data = f.read()

# Also print the remaining functions from decompile_idx_more.json
raw = open(r"_modtools\WeaponLimit\r3\decompile_idx_more.json", "rb").read()
txt = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
d = json.loads(txt[txt.find("{"):])
for fn in d.get("functions", []):
    if fn["address"] in (0x499010, 0x4a40a0, 0x68c950, 0x66a9d0, 0x529ac0, 0x5ac060):
        code = fn.get("code", "")
        has_interest = [line for line in code.splitlines() if any(k in line for k in ("0x154", "0x158", "0x204", "0x20c", "0x3d8", "324a"))]
        print(f"=== {fn['name']} {fn['address_hex']} (interesting lines: {len(has_interest)}) ===")
        for l in has_interest:
            print("  ", l)
        if len(code.splitlines()) <= 60:
            print(code)
        print()
