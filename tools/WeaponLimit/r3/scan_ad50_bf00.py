import json, struct

raw = open(r"_modtools\WeaponLimit\r3\decompile_idx_more3.json", "rb").read()
txt = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
d = json.loads(txt[txt.find("{"):])
for fn in d.get("functions", []):
    code = fn.get("code", "")
    hits = [l for l in code.splitlines() if any(k in l for k in ("0x154", "0x158", "0x204", "0x20c", "0x3d8", "324a"))]
    print(f"=== {fn['name']} {fn['address_hex']} (hits: {len(hits)}) ===")
    for h in hits:
        print("  ", h)

# Also scan .text for all u32 in 0x0324AD50..0x0324BF00
EXE = r"games\t6mp.exe"
with open(EXE, "rb") as f:
    data = f.read()
e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
num_sec = struct.unpack_from("<H", data, e_lfanew + 6)[0]
opt_sz = struct.unpack_from("<H", data, e_lfanew + 20)[0]
opt_off = e_lfanew + 24
ib = struct.unpack_from("<I", data, opt_off + 28)[0]
sec_off = opt_off + opt_sz
for i in range(num_sec):
    o = sec_off + i * 40
    name = data[o : o + 8].split(b"\x00", 1)[0].decode("ascii", "replace")
    vsz, va, rsize, roff = struct.unpack_from("<IIII", data, o + 8)
    if name == ".text":
        t_va, t_off, t_rsize = ib + va, roff, rsize
        break

mv = memoryview(data)[t_off : t_off + t_rsize]
vals = {}
for i in range(0, len(mv) - 3):
    v = struct.unpack_from("<I", mv, i)[0]
    if 0x0324AD50 <= v <= 0x0324BF00:
        vals.setdefault(v, []).append(t_va + i)

print("\n=== All u32 targets in [0x0324AD50..0x0324BF00] referenced in .text ===")
for v in sorted(vals.keys()):
    print(f"  0x{v:08X}: {len(vals[v]):3d} hits -> {[hex(x) for x in vals[v][:8]]}")
