import json

for path in [r"_modtools\WeaponLimit\r3\decompile_idx_more2.json"]:
    raw = open(path, "rb").read()
    txt = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
    d = json.loads(txt[txt.find("{"):])
    for fn in d.get("functions", []):
        code = fn.get("code", "")
        hits = [l for l in code.splitlines() if any(k in l for k in ("0x154", "0x158", "0x204", "0x20c", "0x3d8", "324a"))]
        print(f"=== {fn['name']} {fn['address_hex']} (hits: {len(hits)}) ===")
        for h in hits:
            print("  ", h)
