import sys, idapro

db_path = sys.argv[1]
out_path = sys.argv[2]
idapro.open_database(db_path, True)

import idautils, ida_funcs, idc

out = open(out_path, "w", encoding="utf-8")
def p(*a): print(*a, file=out)

target_funcs = [
    0x402fd0, 0x42ffc0, 0x4b69c0, 0x4b83c0, 0x54f120, 0x55dff0,
    0x569520, 0x570ee0, 0x576dd0, 0x585eb0, 0x5aebf0, 0x5bc0c0,
    0x5bf5c0, 0x5c81e0, 0x5dee50, 0x5e05b0, 0x5ea530, 0x62de20,
    0x696170, 0x6b54a0, 0x6c6fb0, 0x6e4300, 0x6eb060, 0x6f1520,
    0x91a9d0, 0x91aad0, 0x91ab30, 0x91ab90, 0x91ad40, 0x98bf60,
    0x4ed6a0, 0x5514b0, 0x8bece0, 0x972a80, 0x982490, 0x706500,
    0x420210, 0x7e9070, 0x5218b0, 0x51c980
]

for fea in target_funcs:
    f = ida_funcs.get_func(fea)
    if not f:
        p(f"NO FUNC {fea:#x}")
        continue
    p(f"\n=== {f.start_ea:#x} ===")
    for ea in idautils.FuncItems(f.start_ea):
        dis = idc.generate_disasm_line(ea, 0)
        if any(k in dis for k in ["+18h]", "sub_6EB060", "sub_5DEE50", "sub_696170", "sub_4B69C0", "sub_425E80", "memset", "FFFFFF00", "sub_5C08B0", "sub_523590", "sub_5A1540", "sub_56DC80", "sub_684670", "sub_6E6500", "sub_6B7C00", "12h", "sub_7E9070"]):
            p(f"  {ea:#x}: {dis}")

# Also check 0x877220..0x877330
p("\n=== 0x877220..0x877330 ===")
for ea in range(0x877220, 0x877330):
    if idc.get_item_head(ea) == ea:
        dis = idc.generate_disasm_line(ea, 0)
        if any(k in dis for k in ["+18h]", "or ", "and ", "call "]):
            p(f"  {ea:#x}: {dis}")

out.close()
idapro.close_database(False)
print("DONE script8")
