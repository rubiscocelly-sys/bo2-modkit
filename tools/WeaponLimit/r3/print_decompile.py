import json, sys
for path in sys.argv[1:]:
    raw = open(path, "rb").read()
    txt = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
    d = json.loads(txt[txt.find("{"):])
    for f in d.get("functions", []):
        print(f"=== {f['name']} {f['address_hex']} (interior: {f.get('interior_to')}) ===")
        print(f.get("code") or f.get("error"))
        print()
