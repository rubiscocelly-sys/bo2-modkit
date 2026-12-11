import json
raw = open(r"_modtools\WeaponLimit\r3\strings_card.json", "rb").read()
txt = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig")
d = json.loads(txt[txt.find("{"):])
for s in d["strings"]:
    low = s["text"].lower()
    if any(k in low for k in ("hex", "playercard", "calling", "emblem", "weaponoption", "camo")):
        print(f"{s['address_hex']}: {s['text']!r} -> {[f['address_hex'] for f in s['functions']]}")
