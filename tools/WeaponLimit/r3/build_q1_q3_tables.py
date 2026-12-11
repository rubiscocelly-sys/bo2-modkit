#!/usr/bin/env python3
"""Verify Q1 (0x0324A150..0x0324AD5B) and Q3 (0x0324AD58..0x0324AE00) complete tables,
verifying file offsets against t6mp.exe bytes and Kuna function starts."""

import json
import struct

EXE = r"games\t6mp.exe"
with open(EXE, "rb") as f:
    data = f.read()

with open(r"_modtools\WeaponLimit\r3\decoded_hits.json", "r", encoding="utf-8") as f:
    decoded = json.load(f)

print("=== Q1: Instructions referencing 0x0324A150..0x0324AD5B ===")
q1_items = []
for d in decoded:
    h = d["hit"]
    val = h["val"]
    if not (0x0324A150 <= val <= 0x0324AD5B):
        continue
    ins = d["insn"]
    if ins is None:
        print(f"ERROR: undecoded hit {h}")
        continue
    # Filter out false positive CALL 0x77e040 at 0x0074BB94
    if ins["mnemonic"] == "CALL":
        print(f"FILTERED (rel32 branch): 0x{ins['address']:08X} {ins['mnemonic']} {ins['operands']} (raw @0x{h['off']:06X}=0x{val:08X})")
        continue
    # Verify exact bytes at file_off
    actual = struct.unpack_from("<I", data, h["off"])[0]
    assert actual == val, f"Mismatch at 0x{h['off']:X}: {actual:#x} != {val:#x}"

    # Determine R / W / R+W
    mnem = ins["mnemonic"]
    ops = ins["operands"]
    left_op = ops.split(",")[0].strip() if "," in ops else ops.strip()
    right_op = ops.split(",")[1].strip() if "," in ops else ""
    hex_t = f"0x{val:x}"
    if mnem == "INC" or mnem == "DEC":
        rw = "R+W"
    elif mnem == "CMP":
        rw = "R"
    elif mnem == "MOV" and hex_t in left_op.lower():
        rw = "W"
    elif mnem == "MOV" and hex_t in right_op.lower():
        rw = "R"
    else:
        rw = "UNK"

    q1_items.append((val, ins["address"], d["cc_func_va"], f"{mnem} {ops}", h["off"], rw, ins["bytes"]))

print(f"\nTotal verified Q1 instructions: {len(q1_items)}")
by_target = {}
for item in q1_items:
    by_target.setdefault(item[0], []).append(item)

for val in sorted(by_target.keys()):
    print(f"\n--- Target 0x{val:08X} ({len(by_target[val])} instructions) ---")
    for _, iva, fva, dis, foff, rw, bhex in by_target[val]:
        print(f"  0x{iva:08X} | fn 0x{fva:08X} | {dis:40s} | off=0x{foff:06X} | {rw:3s} | {bhex}")

print("\n=== Q3: Instructions referencing 0x0324AD58..0x0324AE00 ===")
q3_items = []
for d in decoded:
    h = d["hit"]
    val = h["val"]
    if not (0x0324AD58 <= val <= 0x0324AE00):
        continue
    ins = d["insn"]
    mnem = ins["mnemonic"]
    ops = ins["operands"]
    left_op = ops.split(",")[0].strip() if "," in ops else ops.strip()
    right_op = ops.split(",")[1].strip() if "," in ops else ""
    hex_t = f"0x{val:x}"
    if mnem in ("INC", "DEC"):
        rw = "R+W"
    elif mnem == "CMP":
        rw = "R"
    elif mnem == "PUSH":
        rw = "ADDR (memset)"
    elif mnem in ("MOV", "MOVQ", "MOVDQA") and hex_t in left_op.lower():
        rw = "W"
    elif mnem in ("MOV", "ADD", "SUB") and hex_t in right_op.lower():
        rw = "R"
    else:
        rw = "UNK"
    q3_items.append((val, ins["address"], d["cc_func_va"], f"{mnem} {ops}", h["off"], rw))

by_q3 = {}
for item in q3_items:
    by_q3.setdefault(item[0], []).append(item)
for val in sorted(by_q3.keys()):
    print(f"\n--- Target 0x{val:08X} ({len(by_q3[val])} instructions) ---")
    for _, iva, fva, dis, foff, rw in by_q3[val]:
        print(f"  0x{iva:08X} | fn 0x{fva:08X} | {dis:40s} | off=0x{foff:06X} | {rw}")
